"""Turns the effects of a project into FFmpeg filters.

The export applies them in stages, each in its own module:

1. ``content_effects`` (zoom, shake, colour filter): on the video, under the banner and frame.
2. ``screen_effects`` (flash, fade, zap): on the whole picture, banner and subtitles included.
3. ``overlay_effects`` (animated text, stickers): images laid on top, with their animation.
4. ``audio_effects`` (sounds): mixed with the clip's sound.
5. ``speed_ramp`` (slow motion, fast forward): changes the pace of picture and sound, last.

Every effect kind is registered in exactly one of these modules.
"""
