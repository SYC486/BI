import numpy as np
import pandas as pd
from datetime import datetime, UTC, timedelta
from statsmodels.tsa.arima.model import ARIMA
from models import db, EquipmentParameterHistory, PredictionResult, Alert
from models import AlertType, AlertSeverity, AlertStatus
import json
import logging

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EquipmentPredictor:
    def __init__(self, equip_id, parameter_type, history_hours=24, forecast_minutes=120, interval_minutes=10):
        """
        初始化设备预测器
        :param equip_id: 设备ID
        :param parameter_type: 参数类型 ("temperature" 或 "pressure")
        :param history_hours: 使用多少小时的历史数据
        :param forecast_minutes: 预测未来多少分钟
        :param interval_minutes: 数据采样间隔（分钟）
        """
        self.equip_id = equip_id
        self.parameter_type = parameter_type
        self.history_hours = history_hours
        self.forecast_minutes = forecast_minutes
        self.interval_minutes = interval_minutes

        # 计算历史数据点数量和预测点数量
        self.history_points = int((history_hours * 60) / interval_minutes)
        self.forecast_points = int(forecast_minutes / interval_minutes)

        # ARIMA模型参数
        self.arima_order = (5, 1, 0)  # (p, d, q)

        # 加载历史数据
        self.history_data = None
        self.df = None

        # 预测结果
        self.forecast_values = None
        self.forecast_timestamps = None
        self.normal_range_low = None
        self.normal_range_high = None
        self.anomaly_indices = []

    def load_history_data(self):
        """加载历史数据"""
        logger.info(f"加载设备 {self.equip_id} 的 {self.parameter_type} 历史数据...")

        # 计算时间范围
        end_time = datetime.now(UTC)
        start_time = end_time - timedelta(hours=self.history_hours)

        # 查询数据库
        history_records = EquipmentParameterHistory.query.filter(
            EquipmentParameterHistory.equip_id == self.equip_id,
            EquipmentParameterHistory.parameter_type == self.parameter_type,
            EquipmentParameterHistory.timestamp >= start_time,
            EquipmentParameterHistory.timestamp <= end_time
        ).order_by(EquipmentParameterHistory.timestamp).all()

        if not history_records or len(history_records) < self.history_points * 0.5:
            logger.warning(f"历史数据不足，仅获取到 {len(history_records)} 条记录")
            return False

        # 转换为DataFrame
        self.history_data = {
            'timestamps': [rec.timestamp for rec in history_records],
            'values': [rec.value for rec in history_records]
        }

        self.df = pd.DataFrame({
            'timestamp': self.history_data['timestamps'],
            'value': self.history_data['values']
        })

        # 计算正常范围（±3σ）
        values = np.array(self.history_data['values'])
        mean = np.mean(values)
        std = np.std(values)
        self.normal_range_low = mean - 3 * std
        self.normal_range_high = mean + 3 * std

        logger.info(f"历史数据加载完成，共 {len(history_records)} 条记录")
        return True

    def train_and_forecast(self):
        """训练ARIMA模型并进行预测"""
        if self.df is None:
            if not self.load_history_data():
                return False

        try:
            logger.info(f"开始训练 {self.equip_id} 的 {self.parameter_type} 预测模型...")

            # 准备时间序列数据
            series = self.df['value'].values

            # 拟合ARIMA模型
            model = ARIMA(series, order=self.arima_order)
            model_fit = model.fit()

            # 预测未来数据点
            self.forecast_values = model_fit.forecast(steps=self.forecast_points)

            # 生成预测时间戳
            last_timestamp = self.history_data['timestamps'][-1]
            self.forecast_timestamps = [
                last_timestamp + timedelta(minutes=self.interval_minutes * (i + 1))
                for i in range(self.forecast_points)
            ]

            # 检测异常
            self.anomaly_indices = []
            for i, value in enumerate(self.forecast_values):
                if value < self.normal_range_low or value > self.normal_range_high:
                    self.anomaly_indices.append(i)

            logger.info(f"预测完成，共 {self.forecast_points} 个时间点，检测到 {len(self.anomaly_indices)} 个异常点")
            return True

        except Exception as e:
            logger.error(f"预测模型训练失败: {str(e)}")
            return False

    def save_predictions(self):
        """保存预测结果到数据库"""
        if self.forecast_values is None or self.forecast_timestamps is None:
            logger.warning("没有预测结果可保存")
            return False

        try:
            # 将预测值和时间戳转换为JSON字符串
            forecast_values_str = json.dumps([round(v, 2) for v in self.forecast_values])
            forecast_timestamps_str = json.dumps([ts.isoformat() for ts in self.forecast_timestamps])
            anomaly_indices_str = json.dumps(self.anomaly_indices) if self.anomaly_indices else None

            # 创建或更新预测结果记录
            prediction = PredictionResult.query.filter_by(
                equip_id=self.equip_id,
                parameter_type=self.parameter_type
            ).order_by(PredictionResult.created_at.desc()).first()

            if prediction and (datetime.now(UTC) - prediction.created_at) < timedelta(minutes=5):
                # 如果5分钟内已有预测结果，更新它
                prediction.forecast_values = forecast_values_str
                prediction.forecast_timestamps = forecast_timestamps_str
                prediction.anomaly_detected = len(self.anomaly_indices) > 0
                prediction.anomaly_indices = anomaly_indices_str
                prediction.normal_range_low = self.normal_range_low
                prediction.normal_range_high = self.normal_range_high
            else:
                # 创建新的预测结果记录
                prediction = PredictionResult(
                    equip_id=self.equip_id,
                    parameter_type=self.parameter_type,
                    forecast_values=forecast_values_str,
                    forecast_timestamps=forecast_timestamps_str,
                    anomaly_detected=len(self.anomaly_indices) > 0,
                    anomaly_indices=anomaly_indices_str,
                    normal_range_low=self.normal_range_low,
                    normal_range_high=self.normal_range_high
                )
                db.session.add(prediction)

            # 如果有异常，创建预测预警
            if self.anomaly_indices:
                param_name = "温度" if self.parameter_type == "temperature" else "压力"
                unit = "°C" if self.parameter_type == "temperature" else "Pa"

                for idx in self.anomaly_indices:
                    # 检查是否已有相同的预警
                    anomaly_time = self.forecast_timestamps[idx]
                    existing_alert = Alert.query.filter(
                        Alert.alert_type == AlertType.PREDICTION,
                        Alert.location == self.equip_id,
                        Alert.status != AlertStatus.RESOLVED,
                        Alert.timestamp >= (datetime.now(UTC) - timedelta(minutes=30))
                    ).first()

                    if not existing_alert:
                        alert = Alert(
                            alert_type=AlertType.PREDICTION,
                            severity=AlertSeverity.CRITICAL,
                            message=f"预测 {anomaly_time.strftime('%H:%M')} 设备{self.equip_id}{param_name}异常: "
                                    f"{self.forecast_values[idx]:.1f}{unit}，超出正常范围",
                            location=self.equip_id,
                            expires_at=self.forecast_timestamps[-1]  # 预测过期时间设为最后一个预测点
                        )
                        db.session.add(alert)
                        logger.info(f"创建预测预警: {alert.message}")

            db.session.commit()
            logger.info("预测结果已保存到数据库")
            return True

        except Exception as e:
            db.session.rollback()
            logger.error(f"保存预测结果失败: {str(e)}")
            return False


def run_all_predictions():
    """为所有设备的所有参数运行预测"""
    from models import EQUIPMENT_IDS  # 从models导入设备ID列表

    logger.info("开始运行所有设备的参数预测...")

    # 为每个设备的温度和压力参数生成预测
    for equip_id in EQUIPMENT_IDS:
        for param_type in ["temperature", "pressure"]:
            predictor = EquipmentPredictor(equip_id, param_type)
            if predictor.train_and_forecast():
                predictor.save_predictions()

    logger.info("所有设备的参数预测完成")


if __name__ == "__main__":
    # 如果直接运行此脚本，执行预测
    from app import app  # 避免循环导入

    with app.app_context():
        run_all_predictions()
