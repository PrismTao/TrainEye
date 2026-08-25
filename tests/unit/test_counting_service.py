"""app/services/counting_service.py 单元测试"""
import numpy as np
import pytest

from app.services.algorithm_registry import algorithm_registry
from app.services.counting_service import CountingAlgorithm

FRAME = np.zeros((10, 10, 3), dtype=np.uint8)
# 竖直线 x=5，从下往上（0,0)->(0,10) 方向
VERTICAL_LINE = [[5.0, 0.0], [5.0, 10.0]]
SQUARE_ZONE = [[0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [0.0, 10.0]]


def det(bbox, track_id=None, class_id=0, class_name="person", confidence=0.9):
    return {
        "bbox": bbox,
        "track_id": track_id,
        "class_id": class_id,
        "class_name": class_name,
        "confidence": confidence,
    }


@pytest.fixture
def algo():
    return CountingAlgorithm()


def test_algorithm_is_registered():
    assert algorithm_registry.get("counting") is CountingAlgorithm


def test_bbox_center():
    assert CountingAlgorithm._bbox_center([0.0, 0.0, 4.0, 6.0]) == (2.0, 3.0)


@pytest.mark.parametrize(
    "point,expected",
    [
        ((1.0, 5.0), 1),  # 有向线段 (5,0)->(5,10) 的左侧
        ((9.0, 5.0), -1),  # 右侧
        ((5.0, 5.0), 0),  # 落在直线上
    ],
)
def test_sign_point_to_line(point, expected):
    assert CountingAlgorithm._sign_point_to_line(point[0], point[1], VERTICAL_LINE) == expected


@pytest.mark.parametrize(
    "point,expected",
    [
        ((5.0, 5.0), True),
        ((15.0, 5.0), False),
        ((-1.0, 5.0), False),
        ((5.0, 20.0), False),
    ],
)
def test_point_in_polygon(point, expected):
    assert CountingAlgorithm._point_in_polygon(point[0], point[1], SQUARE_ZONE) is expected


def test_point_in_polygon_needs_three_vertices():
    assert CountingAlgorithm._point_in_polygon(1.0, 1.0, [[0.0, 0.0], [2.0, 2.0]]) is False


def test_process_without_line_or_zone_returns_basic_results(algo):
    results = algo.process(FRAME, [det([0.0, 0.0, 2.0, 2.0])])

    assert results == [
        {"bbox": [0.0, 0.0, 2.0, 2.0], "class_id": 0, "class_name": "person", "confidence": 0.9}
    ]
    assert algo.count_in == 0 and algo.count_out == 0


def test_process_ignores_short_line_and_zone(algo):
    results = algo.process(
        FRAME,
        [det([0.0, 0.0, 2.0, 2.0])],
        counting_line=[[0.0, 0.0]],
        counting_zone=[[0.0, 0.0], [1.0, 1.0]],
    )

    assert "count_in" not in results[0]
    assert "in_zone" not in results[0]


def test_line_crossing_counts_in(algo):
    # 首帧在右侧(-1)建立历史，次帧移动到左侧(+1) -> in
    algo.process(FRAME, [det([8.0, 4.0, 10.0, 6.0], track_id=1)], counting_line=VERTICAL_LINE)
    results = algo.process(
        FRAME, [det([0.0, 4.0, 2.0, 6.0], track_id=1)], counting_line=VERTICAL_LINE
    )

    assert results[0]["crossed_direction"] == "in"
    assert (algo.count_in, algo.count_out) == (1, 0)


def test_line_crossing_counts_out(algo):
    # 左侧(+1) -> 右侧(-1) 视为 out
    algo.process(FRAME, [det([0.0, 4.0, 2.0, 6.0], track_id=7)], counting_line=VERTICAL_LINE)
    results = algo.process(
        FRAME, [det([8.0, 4.0, 10.0, 6.0], track_id=7)], counting_line=VERTICAL_LINE
    )

    assert results[0]["crossed_direction"] == "out"
    assert (algo.count_in, algo.count_out) == (0, 1)


def test_first_frame_never_counts(algo):
    results = algo.process(
        FRAME, [det([0.0, 4.0, 2.0, 6.0], track_id=1)], counting_line=VERTICAL_LINE
    )

    assert results[0]["crossed_direction"] is None
    assert (algo.count_in, algo.count_out) == (0, 0)


def test_staying_on_same_side_does_not_count(algo):
    for _ in range(3):
        results = algo.process(
            FRAME, [det([0.0, 4.0, 2.0, 6.0], track_id=1)], counting_line=VERTICAL_LINE
        )

    assert results[0]["crossed_direction"] is None
    assert (algo.count_in, algo.count_out) == (0, 0)


def test_point_exactly_on_line_is_not_counted_and_keeps_history(algo):
    algo.process(FRAME, [det([0.0, 4.0, 2.0, 6.0], track_id=1)], counting_line=VERTICAL_LINE)
    on_line = algo.process(
        FRAME, [det([4.0, 4.0, 6.0, 6.0], track_id=1)], counting_line=VERTICAL_LINE
    )

    assert on_line[0]["crossed_direction"] is None
    assert algo._side_history[1] == 1  # 线上点不覆盖历史

    crossed = algo.process(
        FRAME, [det([8.0, 4.0, 10.0, 6.0], track_id=1)], counting_line=VERTICAL_LINE
    )
    assert crossed[0]["crossed_direction"] == "out"


def test_different_track_ids_counted_independently(algo):
    algo.process(
        FRAME,
        [det([8.0, 4.0, 10.0, 6.0], track_id=1), det([8.0, 4.0, 10.0, 6.0], track_id=2)],
        counting_line=VERTICAL_LINE,
    )
    algo.process(
        FRAME,
        [det([0.0, 4.0, 2.0, 6.0], track_id=1), det([0.0, 4.0, 2.0, 6.0], track_id=2)],
        counting_line=VERTICAL_LINE,
    )

    assert algo.count_in == 2


def test_detections_without_track_id_never_accumulate(algo):
    """无 track_id 时按对象身份记录，跨帧无法关联，不应累计计数"""
    algo.process(FRAME, [det([8.0, 4.0, 10.0, 6.0])], counting_line=VERTICAL_LINE)
    algo.process(FRAME, [det([0.0, 4.0, 2.0, 6.0])], counting_line=VERTICAL_LINE)

    assert (algo.count_in, algo.count_out) == (0, 0)


def test_line_results_include_center_and_counts(algo):
    results = algo.process(
        FRAME, [det([0.0, 1.0, 3.0, 4.0], track_id=1)], counting_line=VERTICAL_LINE
    )

    assert results[0]["center"] == [1.5, 2.5]
    assert results[0]["count_in"] == 0
    assert results[0]["count_out"] == 0
    assert results[0]["track_id"] == 1


@pytest.mark.parametrize("bbox", [None, [], [1.0, 2.0, 3.0]])
def test_invalid_bboxes_are_skipped(algo, bbox):
    assert algo.process(FRAME, [det(bbox, track_id=1)], counting_line=VERTICAL_LINE) == []
    assert algo.process(FRAME, [det(bbox)], counting_zone=SQUARE_ZONE) == []


def test_zone_counting_reports_current_in_zone(algo):
    detections = [
        det([4.0, 4.0, 6.0, 6.0]),  # 区域内
        det([4.0, 4.0, 6.0, 6.0]),  # 区域内
        det([20.0, 20.0, 22.0, 22.0]),  # 区域外
    ]

    results = algo.process(FRAME, detections, counting_zone=SQUARE_ZONE)

    assert [r["in_zone"] for r in results] == [True, True, False]
    assert {r["current_in_zone"] for r in results} == {2}


def test_zone_counting_is_per_frame(algo):
    algo.process(FRAME, [det([4.0, 4.0, 6.0, 6.0])], counting_zone=SQUARE_ZONE)
    results = algo.process(FRAME, [det([20.0, 20.0, 22.0, 22.0])], counting_zone=SQUARE_ZONE)

    assert results[0]["current_in_zone"] == 0


def test_line_takes_precedence_over_zone(algo):
    results = algo.process(
        FRAME,
        [det([0.0, 4.0, 2.0, 6.0], track_id=1)],
        counting_line=VERTICAL_LINE,
        counting_zone=SQUARE_ZONE,
    )

    assert "count_in" in results[0]
    assert "in_zone" not in results[0]


def test_process_caches_line_and_zone_definitions(algo):
    algo.process(FRAME, [], counting_line=VERTICAL_LINE, counting_zone=SQUARE_ZONE)

    assert algo._counting_line == VERTICAL_LINE
    assert algo._counting_zone == SQUARE_ZONE


def test_reset_clears_counts_but_keeps_definitions(algo):
    algo.process(FRAME, [det([0.0, 4.0, 2.0, 6.0], track_id=1)], counting_line=VERTICAL_LINE)
    algo.process(FRAME, [det([8.0, 4.0, 10.0, 6.0], track_id=1)], counting_line=VERTICAL_LINE)

    algo.reset()

    assert (algo.count_in, algo.count_out) == (0, 0)
    assert algo._side_history == {}
    assert algo._counting_line == VERTICAL_LINE
