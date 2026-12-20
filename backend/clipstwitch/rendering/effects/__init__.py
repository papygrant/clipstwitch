"""Turns the effects of a project into FFmpeg filters.

The export applies them in stages, each in its own module:

1. ``content_effects`` (zoom, shake, colour filter): on the video, under the banner and frame.
2. ``screen_effects`` (flash, fade, zap): on the whole picture, banner included.
3. ``overlay_effects`` (animated text, stickers): images laid on top, with their animation.
4. ``audio_effects`` (sounds): mixed with the clip's sound.
5. ``playback_timeline`` (slow motion, fast forward, freeze frame, instant replay): plays the
   finished picture and sound in the order of ``domain.playback_timeline``, last.

Before them, ``scene_transitions`` joins the scenes (crossfade, slide), and ``expand_effects``
(domain) turns the effects made of others (dramatic moment) into simple ones.

Every effect kind is registered in exactly one of these modules.
"""
