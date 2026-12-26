from clipstwitch.domain.geometry import NormalizedRect
from clipstwitch.domain.layout import CanvasSlot
from clipstwitch.domain.slot_placement import SlotAlignment, contained_placement, fills_slot

SLOT = CanvasSlot(x=0, y=100, width=1000, height=500)  # 2:1


def test_a_crop_of_the_slot_shape_fills_it():
    crop = NormalizedRect(x=0, y=0, width=0.5, height=0.5)  # 1000x500 pixels of a 2000x1000 video

    placement = contained_placement(crop, 2000, 1000, SLOT, SlotAlignment())

    assert placement == SLOT
    assert fills_slot(placement, SLOT)


def test_a_taller_crop_keeps_its_shape_and_sits_where_the_user_put_it():
    crop = NormalizedRect(x=0, y=0, width=0.25, height=0.5)  # 500x500 pixels: square

    centred = contained_placement(crop, 2000, 1000, SLOT, SlotAlignment())
    on_the_right = contained_placement(crop, 2000, 1000, SLOT, SlotAlignment(x=1))

    assert (centred.x, centred.y, centred.width, centred.height) == (250, 100, 500, 500)
    assert on_the_right.x == 500
    assert not fills_slot(centred, SLOT)


def test_a_wider_crop_fills_the_width_with_black_above_and_below():
    crop = NormalizedRect(x=0, y=0, width=1, height=0.25)  # 2000x250 pixels: 8:1

    placement = contained_placement(crop, 2000, 1000, SLOT, SlotAlignment(y=0))

    assert (placement.x, placement.y, placement.width, placement.height) == (0, 100, 1000, 126)


def test_a_crop_almost_of_the_slot_shape_fills_it_without_a_black_line():
    crop = NormalizedRect(x=0, y=0, width=0.5, height=0.502)  # rounding of a crop fitted to the slot

    assert contained_placement(crop, 2000, 1000, SLOT, SlotAlignment()) == SLOT
