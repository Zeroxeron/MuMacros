"""Template image loading and matching for the find-template action.

The alpha-aware normalized-correlation routine is adapted from the supplied
_misc/vision.py matcher. Game-specific sprite tracking and MSS capture were not
needed; frames are supplied lazily by the platform capture adapter.
"""

from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from ..actions.registry import ActionContext, ActionHandlerError


@dataclass(frozen=True)
class ImageTemplate:
    """Prepared template image; BGR and grayscale data are retained once."""

    color: np.ndarray
    grayscale: np.ndarray
    mask: np.ndarray
    width: int
    height: int


@dataclass(frozen=True)
class Match:
    x: int
    y: int
    width: int
    height: int
    score: float

    @property
    def center(self) -> tuple[int, int]:
        return self.x + self.width // 2, self.y + self.height // 2


def _prepare_template(image: np.ndarray, source: str = "template") -> ImageTemplate:
    if image is None or not isinstance(image, np.ndarray) or image.size == 0:
        raise ActionHandlerError(f"Unable to decode template image: {source}")

    if image.ndim == 2:
        gray = image
        color = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
        mask = np.full(image.shape[:2], 255, dtype=np.uint8)
    elif image.ndim == 3 and image.shape[2] == 4:
        color = image[:, :, :3]
        gray = cv2.cvtColor(color, cv2.COLOR_BGR2GRAY)
        mask = image[:, :, 3]
    elif image.ndim == 3 and image.shape[2] == 3:
        color = image
        gray = cv2.cvtColor(color, cv2.COLOR_BGR2GRAY)
        mask = np.full(image.shape[:2], 255, dtype=np.uint8)
    else:
        raise ActionHandlerError(
            f"Unsupported template image shape {image.shape!r}: {source}"
        )

    mask_float = mask.astype(np.float32) / 255.0
    if float(mask_float.sum()) < 2.0:
        raise ActionHandlerError(
            f"Template has too few visible pixels (fully transparent?): {source}"
        )

    height, width = gray.shape[:2]
    return ImageTemplate(
        color=np.ascontiguousarray(color.astype(np.float32)),
        grayscale=np.ascontiguousarray(gray.astype(np.float32)),
        mask=np.ascontiguousarray(mask_float),
        width=int(width),
        height=int(height),
    )


def load_template(path: str | Path) -> ImageTemplate:
    template_path = Path(path).expanduser()
    if not template_path.is_file():
        raise ActionHandlerError(f"Template image does not exist: {template_path}")
    image = cv2.imread(str(template_path), cv2.IMREAD_UNCHANGED)
    if image is None:
        raise ActionHandlerError(f"Could not read template image: {template_path}")
    return _prepare_template(image, str(template_path))


def _masked_normalized_correlation(
    image: np.ndarray,
    template: np.ndarray,
    mask: np.ndarray,
) -> np.ndarray:
    """Brightness-normalized correlation that ignores transparent template pixels.

    Supports both grayscale and BGR data. The implementation uses OpenCV's
    correlation kernels and accumulates the per-channel covariance/variance.
    """
    if image.ndim == 2:
        image_channels = (image,)
        template_channels = (template,)
    else:
        image_channels = tuple(image[:, :, channel] for channel in range(image.shape[2]))
        template_channels = tuple(
            template[:, :, channel] for channel in range(template.shape[2])
        )

    visible_weight = float(mask.sum())
    if visible_weight < 2.0:
        return np.empty((0, 0), dtype=np.float32)

    numerator = None
    image_variance = None
    template_variance = 0.0

    for image_channel, template_channel in zip(image_channels, template_channels):
        sum_image = cv2.matchTemplate(image_channel, mask, cv2.TM_CCORR)
        sum_image_sq = cv2.matchTemplate(
            image_channel * image_channel, mask, cv2.TM_CCORR
        )
        sum_image_template = cv2.matchTemplate(
            image_channel, template_channel * mask, cv2.TM_CCORR
        )

        sum_template = float(np.sum(template_channel * mask))
        sum_template_sq = float(np.sum(template_channel * template_channel * mask))

        channel_numerator = (
            sum_image_template - (sum_image * sum_template / visible_weight)
        )
        channel_variance = np.maximum(
            sum_image_sq - (sum_image * sum_image / visible_weight), 0.0
        )
        channel_template_variance = max(
            sum_template_sq - (sum_template * sum_template / visible_weight), 0.0
        )

        numerator = (
            channel_numerator if numerator is None else numerator + channel_numerator
        )
        image_variance = (
            channel_variance
            if image_variance is None
            else image_variance + channel_variance
        )
        template_variance += channel_template_variance

    if template_variance < 1e-6 or numerator is None or image_variance is None:
        return np.zeros_like(numerator, dtype=np.float32)

    denominator = np.sqrt(image_variance * template_variance)
    response = np.zeros_like(numerator, dtype=np.float32)
    np.divide(numerator, denominator, out=response, where=denominator > 1e-6)
    return np.clip(np.nan_to_num(response), -1.0, 1.0)


def find_best_match(
    frame_bgr: np.ndarray,
    template: ImageTemplate,
    grayscale: bool = True,
) -> Match | None:
    if not isinstance(frame_bgr, np.ndarray) or frame_bgr.ndim != 3:
        raise ActionHandlerError("Screen capture returned an invalid image")
    frame_height, frame_width = frame_bgr.shape[:2]
    if frame_width < template.width or frame_height < template.height:
        return None

    if grayscale:
        frame = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY).astype(np.float32)
        template_image = template.grayscale
    else:
        frame = frame_bgr.astype(np.float32, copy=False)
        template_image = template.color

    if np.all(template.mask >= 0.999):
        spatial_variance = (
            float(np.var(template_image, axis=(0, 1)).sum())
            if template_image.ndim == 3
            else float(np.var(template_image))
        )
        if spatial_variance < 1e-6:
            raise ActionHandlerError(
                "Template has insufficient visual detail for reliable matching"
            )
        method = cv2.TM_CCOEFF_NORMED
        response = cv2.matchTemplate(frame, template_image, method)
    else:
        response = _masked_normalized_correlation(
            frame, template_image, template.mask
        )

    if response.size == 0:
        return None
    _minimum, maximum, _minimum_location, maximum_location = cv2.minMaxLoc(response)
    score = float(maximum)
    if not math.isfinite(score):
        return None
    return Match(
        x=int(maximum_location[0]),
        y=int(maximum_location[1]),
        width=template.width,
        height=template.height,
        score=score,
    )


def _get_template(action_data: dict[str, Any], context: ActionContext) -> ImageTemplate:
    path = Path(str(action_data.get("path", "")).strip()).expanduser()
    if not str(action_data.get("path", "")).strip():
        raise ActionHandlerError("Choose an image template before running this action")
    try:
        resolved = path.resolve(strict=True)
        stat = resolved.stat()
    except OSError as exc:
        raise ActionHandlerError(f"Template image does not exist: {path}") from exc

    cache = context.resources.setdefault("template_image_cache", {})
    cache_key = (str(resolved), stat.st_mtime_ns, stat.st_size)
    template = cache.get(cache_key)
    if template is None:
        template = load_template(resolved)
        # Keep this cache bounded: a macro normally uses only a handful of files.
        if len(cache) >= 32:
            cache.clear()
        cache[cache_key] = template
    return template


def execute_template_search(
    action: dict[str, Any],
    context: ActionContext,
) -> Match | None:
    """Search until a match or timeout, optionally clicking/pressing on it.

    The frame provider is only called from this action. The search deliberately
    does not poll the playback stop event: an in-progress image search is atomic
    from the macro's point of view and always completes or times out. Playback
    cancellation is observed by the scheduler before the next macro action.
    """
    data = action.get("data", {})
    template = _get_template(data, context)
    if context.frame_provider is None:
        raise ActionHandlerError("No screen/window capture provider is configured")

    grayscale = bool(data.get("grayscale", True))
    timeout = float(data.get("timeout", 3.0))
    threshold = float(data.get("threshold", 0.8))
    refresh_rate = float(data.get("refresh_rate", 0.05))

    started = time.monotonic()
    deadline = started + timeout
    best_score = float("-inf")
    found: tuple[Match, tuple[int, int]] | None = None

    while True:
        try:
            frame = context.frame_provider()
            image = getattr(frame, "image", None)
            origin = getattr(frame, "origin", None)
            if image is None or origin is None:
                raise ActionHandlerError(
                    "Capture provider must return an object with image and origin"
                )
            match = find_best_match(image, template, grayscale=grayscale)
        except ActionHandlerError:
            raise
        except Exception as exc:
            raise ActionHandlerError(f"Unable to capture/search the screen: {exc}") from exc

        if match is not None:
            best_score = max(best_score, match.score)
            if match.score >= threshold:
                found = (match, (int(origin[0]), int(origin[1])))
                break

        remaining = deadline - time.monotonic()
        if remaining <= 0:
            # A miss is a normal conditional-action outcome, not an execution
            # error. Continue the macro without a popup or input side effect.
            if context.logger:
                context.logger.debug(
                    "Template not found within %.3fs (best %.3f, required %.3f)",
                    timeout, max(best_score, 0.0), threshold,
                )
            return None
        # Intentionally use sleep, not stop_event.wait(): template search itself
        # is not interrupted by the macro stop hotkey.
        time.sleep(min(refresh_rate, remaining))

    match, origin = found
    if context.logger:
        context.logger.info(
            "Template matched at (%d, %d), similarity %.3f",
            match.x + origin[0], match.y + origin[1], match.score,
        )

    press_actions: list[tuple[dict[str, Any], dict[str, Any]]] = []
    if bool(data.get("click", True)):
        if bool(data.get("random_area", True)):
            # Restrict random clicks to visible template pixels so transparent
            # PNG padding is never selected as the click point.
            visible_y, visible_x = np.where(template.mask > 0.0)
            index = random.randrange(len(visible_x))
            local_x = match.x + int(visible_x[index])
            local_y = match.y + int(visible_y[index])
        else:
            local_x, local_y = match.center

        screen_x = int(origin[0]) + local_x
        screen_y = int(origin[1]) + local_y
        mouse_data = {"x": screen_x, "y": screen_y, "button": "left"}
        press_actions.append((
            {"type": "mouse_down", "time": 0.0, "data": mouse_data},
            {"type": "mouse_up", "time": 0.0, "data": mouse_data},
        ))

    key_press = data.get("key_press")
    if key_press is not None and str(key_press).strip():
        key_data = {"key": str(key_press).strip()}
        press_actions.append((
            {"type": "key_down", "time": 0.0, "data": key_data},
            {"type": "key_up", "time": 0.0, "data": key_data},
        ))

    if press_actions:
        if context.input_backend is None:
            raise ActionHandlerError(
                "Template search has click/key press enabled, but no input sender is available"
            )

        attempted_releases: list[dict[str, Any]] = []

        def release_inputs() -> None:
            release_errors: list[Exception] = []
            for release_action in reversed(attempted_releases):
                try:
                    context.input_backend.execute(release_action)
                except Exception as exc:
                    release_errors.append(exc)
            if release_errors:
                raise release_errors[0]

        try:
            for press_action, release_action in press_actions:
                # Queue the release before the press call: a backend may raise
                # after partially delivering a down event.
                attempted_releases.append(release_action)
                context.input_backend.execute(press_action)
            press_time = float(data.get("press_time", 0.05))
            if press_time:
                time.sleep(press_time)
        except BaseException:
            try:
                release_inputs()
            except Exception:
                if context.logger:
                    context.logger.exception("Failed to release template-search inputs")
            raise
        else:
            release_inputs()

    return match
