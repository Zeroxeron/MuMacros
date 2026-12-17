"""Audio and image-related actions."""

from __future__ import annotations

from pathlib import Path

from ..registry import ActionContext, ActionHandlerError, ActionRegistry


def register_media_handlers(registry: ActionRegistry) -> None:
    registry.register("play_sound", play_sound)
    registry.register("find_template", find_template)
    registry.register("screenshot", save_screenshot)


def play_sound(action: dict, context: ActionContext) -> None:
    path = Path(action["data"]["path"]).expanduser()
    if not path.is_file():
        raise ActionHandlerError(f"Sound file does not exist: {path}")
    try:
        import pygame
    except ImportError as exc:
        raise ActionHandlerError(
            "Sound playback requires pygame (install requirements.txt)"
        ) from exc
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        sound = pygame.mixer.Sound(str(path))
        sound.set_volume(float(action["data"].get("volume", 1.0)))
        channel = sound.play()
        channels = context.resources.setdefault("sound_channels", [])
        channels.append((sound, channel))
        context.resources["sound_channels"] = [
            item for item in channels if item[1] is not None and item[1].get_busy()
        ]
    except Exception as exc:
        raise ActionHandlerError(f"Unable to play sound: {exc}") from exc


def find_template(action: dict, context: ActionContext) -> None:
    # Imported lazily so ordinary macros do not load OpenCV or initialize any
    # screen-capture resources unless this action is actually encountered.
    from ...vision.template_search import execute_template_search

    execute_template_search(action, context)


def save_screenshot(action: dict, context: ActionContext) -> None:
    """Save an on-demand frame as the next s_N image in screenshots/.

    A non-empty ``path`` overrides the output directory. Any capture or write
    failure is non-fatal by design: optional screenshot actions must not abort
    the macro that contains them.
    """
    try:
        if context.frame_provider is None:
            raise RuntimeError("No screen/window capture provider is configured")

        frame = context.frame_provider()
        image = getattr(frame, "image", frame)
        if image is None:
            raise RuntimeError("Screen capture returned no image")

        project_root = Path(context.resources.get("project_root", Path.cwd()))
        output_value = str(action["data"].get("path", "")).strip()
        output_dir = Path(output_value).expanduser() if output_value else project_root / "screenshots"
        if not output_dir.is_absolute():
            output_dir = project_root / output_dir
        output_dir.mkdir(parents=True, exist_ok=True)

        image_format = str(action["data"].get("format", "png")).lower()
        extension = "jpg" if image_format == "jpg" else "png"
        counters = context.resources.setdefault("screenshot_counters", {})
        counter_key = (str(output_dir.resolve()), extension)
        index = max(1, int(counters.get(counter_key, 1)))
        while True:
            destination = output_dir / f"s_{index}.{extension}"
            if not destination.exists():
                break
            index += 1
        # Reserve the number in memory as well, so two screenshots in one
        # macro never reuse a name even when an encoder/mock returns without
        # creating a file (or while the file system is still flushing it).
        counters[counter_key] = index + 1

        import cv2
        if not cv2.imwrite(str(destination), image):
            raise OSError(f"Image encoder could not write {destination}")
        if context.logger is not None:
            context.logger.info("Screenshot saved: %s", destination)
    except Exception as exc:
        logger = context.logger
        if logger is not None:
            try:
                logger.warning("Action screenshot was skipped: %s", exc)
            except Exception:
                pass
