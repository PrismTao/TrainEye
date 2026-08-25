import logging
from typing import List


class BaseAttentionTracker:
    def reset(self):
        """重置追踪器状态"""
        self.tracks = []
        self.next_id = 1
        self.frame_count = 0
        self.single_target_mode = False
        self.target_id = None

    def compute_iou(self, box1: List[float], box2: List[float]) -> float:
        """
        计算两个边界框的IOU

        参数:
            box1 (List[float]): 第一个边界框 [x1, y1, x2, y2]
            box2 (List[float]): 第二个边界框 [x1, y1, x2, y2]

        返回:
            float: IOU值
        """
        try:
            tracker_logger = logging.getLogger(self.__class__.__module__)
            # 确保边界框至少有4个元素
            if len(box1) < 4 or len(box2) < 4:
                tracker_logger.warning(f"边界框维度不足4: box1={len(box1)}, box2={len(box2)}")
                # 填充边界框
                if len(box1) < 4:
                    box1 = box1 + [0] * (4 - len(box1))
                if len(box2) < 4:
                    box2 = box2 + [0] * (4 - len(box2))

            # 确保边界框坐标是浮点数
            x1_1, y1_1, x2_1, y2_1 = map(float, box1[:4])
            x1_2, y1_2, x2_2, y2_2 = map(float, box2[:4])

            # 计算交集区域
            x1_i = max(x1_1, x1_2)
            y1_i = max(y1_1, y1_2)
            x2_i = min(x2_1, x2_2)
            y2_i = min(y2_1, y2_2)

            if x2_i < x1_i or y2_i < y1_i:
                return 0.0

            intersection = (x2_i - x1_i) * (y2_i - y1_i)

            # 计算各自面积
            area1 = (x2_1 - x1_1) * (y2_1 - y1_1)
            area2 = (x2_2 - x1_2) * (y2_2 - y1_2)

            # 计算IOU
            iou = intersection / (area1 + area2 - intersection + 1e-6)

            return iou
        except Exception as e:
            tracker_logger.warning(f"计算IOU时出错: {str(e)}")
            return 0.0

    def predict(self):
        """预测所有轨迹的下一个位置"""
        for track in self.tracks:
            # 获取最后一个边界框
            box = track['boxes'][-1]

            # 如果有足够的历史记录，使用卡尔曼滤波或简单线性预测
            if len(track['boxes']) >= 2:
                prev_box = track['boxes'][-2]

                # 计算速度
                vx = box[0] - prev_box[0]
                vy = box[1] - prev_box[1]
                vw = (box[2] - box[0]) - (prev_box[2] - prev_box[0])
                vh = (box[3] - box[1]) - (prev_box[3] - prev_box[1])

                # 预测下一个位置
                x1 = box[0] + vx
                y1 = box[1] + vy
                x2 = box[2] + vx + vw
                y2 = box[3] + vy + vh

                track['predicted_box'] = [x1, y1, x2, y2]
            else:
                # 如果没有足够的历史记录，使用当前位置作为预测
                track['predicted_box'] = box
