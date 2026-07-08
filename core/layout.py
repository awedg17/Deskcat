"""Composite anchors for assembling the cat from processed sprites.

Values calibrated visually against assets/sprites/cat_normal.png
(see tools/prepare_sprites.py for the asset pipeline).

All ratios are relative to the drawn body width/height so they
survive any scale setting.
"""


class PoseAnchor:
    """Where the head sits on a given body pose."""

    def __init__(self, head_width: float, head_cx: float, head_overlap: float):
        self.head_width = head_width      # head width as fraction of body width
        self.head_cx = head_cx            # head center x as fraction of body width
        self.head_overlap = head_overlap  # fraction of head height overlapping body top


class CatLayout:
    # body_neutral includes the tail curling left, so the sitting body
    # is right-of-center within the sprite content.
    # Used for all states: normal, petting, angry, typing
    NEUTRAL = PoseAnchor(head_width=0.72, head_cx=0.67, head_overlap=0.44)

    # Burnt/exhausted state - head positioned higher up
    BURNT = PoseAnchor(head_width=0.72, head_cx=0.67, head_overlap=0.25)
