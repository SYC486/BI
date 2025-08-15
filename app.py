import os
from flask import Flask, render_template, jsonify, request, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta, UTC
import enum
import random
import threading
import time
from sqlalchemy import and_

# 初始化Flask应用
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///mes_dashboard.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# 设备ID列表
EQUIPMENT_IDS = ["EQP-001", "EQP-002", "EQP-003", "EQP-004", "EQP-005", "EQP-006"]


# 预警状态枚举
class AlertStatus(enum.Enum):
    NEW = "new"  # 新预警
    PROCESSING = "processing"  # 处理中
    RESOLVED = "resolved"  # 已解决


# 数据模型定义
class ProductionData(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    line_id = db.Column(db.String(20), nullable=False)
    plan_quantity = db.Column(db.Integer, nullable=False)
    actual_quantity = db.Column(db.Integer, nullable=False)
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(UTC), nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "line_id": self.line_id,
            "plan_quantity": self.plan_quantity,
            "actual_quantity": self.actual_quantity,
            "timestamp": self.timestamp.isoformat()
        }


class EquipmentData(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    equip_id = db.Column(db.String(20), nullable=False)
    status = db.Column(db.String(20), nullable=False)  # running, stopped, maintenance
    temperature = db.Column(db.Float)
    pressure = db.Column(db.Float)
    oee = db.Column(db.Float)  # 设备综合效率
    warning = db.Column(db.Boolean, default=False)
    warning_msg = db.Column(db.String(200))
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(UTC), nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "equip_id": self.equip_id,
            "status": self.status or "unknown",
            "temperature": self.temperature or 0.0,
            "pressure": self.pressure or 0.0,
            "oee": self.oee or 0.0,
            "warning": self.warning if self.warning is not None else False,
            "warning_msg": self.warning_msg or ""
        }


class QualityData(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    batch_id = db.Column(db.String(20), nullable=False)
    pass_quantity = db.Column(db.Integer, nullable=False)
    fail_quantity = db.Column(db.Integer, nullable=False)
    defect_types = db.Column(db.String(200))  # 存储缺陷类型字典
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(UTC), nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "batch_id": self.batch_id,
            "pass_quantity": self.pass_quantity,
            "fail_quantity": self.fail_quantity,
            "defect_types": self.defect_types,
            "timestamp": self.timestamp.isoformat()
        }


class MaterialData(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    material_id = db.Column(db.String(20), nullable=False)
    name = db.Column(db.String(50), nullable=False)
    current_stock = db.Column(db.Integer, nullable=False)
    safety_stock = db.Column(db.Integer, nullable=False)
    warning = db.Column(db.Boolean, default=False)
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC),
                          nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "material_id": self.material_id,
            "name": self.name,
            "current_stock": self.current_stock,
            "safety_stock": self.safety_stock,
            "warning": self.warning
        }


class EnergyData(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    electricity = db.Column(db.Float, nullable=False)  # 电力消耗 kWh
    water = db.Column(db.Float, nullable=False)  # 水资源消耗 m³
    gas = db.Column(db.Float, nullable=False)  # 燃气消耗 m³
    energy_cost = db.Column(db.Float, nullable=False)  # 能耗成本
    deviation = db.Column(db.Float)  # 与平均值的偏差百分比
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(UTC), nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "electricity": self.electricity,
            "water": self.water,
            "gas": self.gas,
            "energy_cost": self.energy_cost,
            "deviation": self.deviation,
            "timestamp": self.timestamp.isoformat()
        }


class SafetyData(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    area = db.Column(db.String(50), nullable=False)
    safety_score = db.Column(db.Integer, nullable=False)  # 安全评分 0-100
    warning = db.Column(db.Boolean, default=False)
    warning_msg = db.Column(db.String(200))
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC),
                          nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "area": self.area,
            "safety_score": self.safety_score,
            "warning": self.warning,
            "warning_msg": self.warning_msg or ""
        }


class Alert(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    alert_type = db.Column(db.String(50),
                           nullable=False)  # production/equipment/quality/material/energy/safety/prediction
    severity = db.Column(db.String(20), nullable=False)  # critical/warning
    message = db.Column(db.String(200), nullable=False)
    location = db.Column(db.String(100), nullable=False)
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(UTC), nullable=False)
    status = db.Column(db.Enum(AlertStatus), default=AlertStatus.NEW, nullable=False)
    handler = db.Column(db.String(50))
    processed_time = db.Column(db.DateTime)
    resolved_time = db.Column(db.DateTime)

    def to_dict(self):
        return {
            "id": self.id,
            "alert_type": self.alert_type,
            "severity": self.severity,
            "message": self.message,
            "location": self.location,
            "timestamp": self.timestamp.isoformat(),
            "status": self.status.value,
            "handler": self.handler,
            "processed_time": self.processed_time.isoformat() if self.processed_time else None,
            "resolved_time": self.resolved_time.isoformat() if self.resolved_time else None
        }


class EquipmentParameter(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    equip_id = db.Column(db.String(20), nullable=False)
    parameter = db.Column(db.String(20), nullable=False)  # temperature/pressure
    value = db.Column(db.Float, nullable=False)
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(UTC), nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "equip_id": self.equip_id,
            "parameter": self.parameter,
            "value": self.value,
            "timestamp": self.timestamp.isoformat()
        }


class PredictionResult(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    equip_id = db.Column(db.String(20), nullable=False)
    parameter = db.Column(db.String(20), nullable=False)  # temperature/pressure
    forecast_values = db.Column(db.PickleType, nullable=False)  # 存储预测值数组
    forecast_timestamps = db.Column(db.PickleType, nullable=False)  # 存储预测时间戳数组
    normal_range_low = db.Column(db.Float, nullable=False)
    normal_range_high = db.Column(db.Float, nullable=False)
    anomaly_detected = db.Column(db.Boolean, default=False)
    anomaly_indices = db.Column(db.PickleType)  # 存储异常索引
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(UTC), nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "equip_id": self.equip_id,
            "parameter": self.parameter,
            "forecast_values": self.forecast_values,
            "forecast_timestamps": [ts.isoformat() for ts in self.forecast_timestamps],
            "normal_range_low": self.normal_range_low,
            "normal_range_high": self.normal_range_high,
            "anomaly_detected": self.anomaly_detected,
            "anomaly_indices": self.anomaly_indices or [],
            "timestamp": self.timestamp.isoformat()
        }


# 数据生成函数
def generate_production_data():
    lines = ["L1", "L2", "L3", "L4"]
    for line in lines:
        plan = random.randint(800, 1200)
        actual = random.randint(int(plan * 0.7), plan)

        # 生成生产预警
        rate = actual / plan * 100
        if rate < 75:
            alert = Alert(
                alert_type="production",
                severity="warning",
                message=f"生产计划达成率低: {rate:.1f}%",
                location=line
            )
            db.session.add(alert)

        data = ProductionData(
            line_id=line,
            plan_quantity=plan,
            actual_quantity=actual
        )
        db.session.add(data)

    db.session.commit()


def generate_equipment_data():
    for equip_id in EQUIPMENT_IDS:
        status = random.choices(
            ["running", "stopped", "maintenance"],
            weights=[0.8, 0.1, 0.1]
        )[0]

        temperature = round(random.uniform(35, 65), 1)
        pressure = round(random.uniform(80, 120), 1)
        oee = round(random.uniform(65, 98), 1)

        warning = False
        warning_msg = ""

        # 温度预警
        if temperature > 60:
            warning = True
            warning_msg += f"温度过高({temperature}°C)；"
            alert = Alert(
                alert_type="equipment",
                severity="critical" if temperature > 63 else "warning",
                message=f"设备温度过高: {temperature}°C",
                location=equip_id
            )
            db.session.add(alert)
        elif temperature < 40:
            warning = True
            warning_msg += f"温度过低({temperature}°C)；"

        # 压力预警
        if pressure > 115:
            warning = True
            warning_msg += f"压力过高({pressure}Pa)；"
            alert = Alert(
                alert_type="equipment",
                severity="critical" if pressure > 118 else "warning",
                message=f"设备压力过高: {pressure}Pa",
                location=equip_id
            )
            db.session.add(alert)
        elif pressure < 85:
            warning = True
            warning_msg += f"压力过低({pressure}Pa)；"

        # OEE预警
        if oee < 70:
            warning = True
            warning_msg += f"OEE过低({oee}%)；"
            alert = Alert(
                alert_type="equipment",
                severity="warning",
                message=f"设备OEE过低: {oee}%",
                location=equip_id
            )
            db.session.add(alert)

        # 状态预警
        if status == "stopped":
            warning = True
            warning_msg += "设备已停机；"
            alert = Alert(
                alert_type="equipment",
                severity="critical",
                message="设备意外停机",
                location=equip_id
            )
            db.session.add(alert)

        # 保存设备数据
        data = EquipmentData(
            equip_id=equip_id,
            status=status,
            temperature=temperature,
            pressure=pressure,
            oee=oee,
            warning=warning,
            warning_msg=warning_msg.rstrip('；')
        )
        db.session.add(data)

    db.session.commit()


def generate_quality_data():
    batch_prefix = "B" + datetime.now(UTC).strftime("%Y%m%d")
    for i in range(1, 6):
        batch_id = f"{batch_prefix}-{i:02d}"
        total = random.randint(300, 500)
        fail = random.randint(0, int(total * 0.05))
        pass_qty = total - fail

        # 缺陷类型统计
        defects = {
            "外观不良": random.randint(0, fail // 2),
            "尺寸超差": random.randint(0, fail // 2),
            "性能不达标": random.randint(0, fail // 3)
        }
        # 确保缺陷总数不超过不合格数量
        defect_total = sum(defects.values())
        if defect_total > fail:
            scale = fail / defect_total
            for key in defects:
                defects[key] = int(defects[key] * scale)

        defects_str = str(defects)

        # 质量预警
        if fail > 0:
            pass_rate = pass_qty / total * 100
            if pass_rate < 95:
                alert = Alert(
                    alert_type="quality",
                    severity="critical" if pass_rate < 90 else "warning",
                    message=f"批次合格率低: {pass_rate:.1f}%",
                    location=batch_id
                )
                db.session.add(alert)

        data = QualityData(
            batch_id=batch_id,
            pass_quantity=pass_qty,
            fail_quantity=fail,
            defect_types=defects_str
        )
        db.session.add(data)

    db.session.commit()


def generate_material_data():
    materials = [
        {"id": "MAT-001", "name": "钢板A3", "safety": 500},
        {"id": "MAT-002", "name": "铝材6061", "safety": 300},
        {"id": "MAT-003", "name": "铜管T2", "safety": 200},
        {"id": "MAT-004", "name": "塑料粒子PP", "safety": 1000},
        {"id": "MAT-005", "name": "螺丝M5", "safety": 5000}
    ]

    # 先删除现有物料数据
    db.session.query(MaterialData).delete()

    for mat in materials:
        current = random.randint(int(mat["safety"] * 0.5), int(mat["safety"] * 2))
        warning = current < mat["safety"]

        if warning:
            alert = Alert(
                alert_type="material",
                severity="critical" if current < mat["safety"] * 0.7 else "warning",
                message=f"物料库存不足: 当前{current}, 安全库存{mat['safety']}",
                location=mat["name"]
            )
            db.session.add(alert)

        data = MaterialData(
            material_id=mat["id"],
            name=mat["name"],
            current_stock=current,
            safety_stock=mat["safety"],
            warning=warning
        )
        db.session.add(data)

    db.session.commit()


def generate_energy_data():
    # 基础能耗值
    base_electricity = 5000.0
    base_water = 120.0
    base_gas = 300.0

    # 随机波动
    electricity = round(base_electricity * random.uniform(0.9, 1.1), 2)
    water = round(base_water * random.uniform(0.9, 1.1), 2)
    gas = round(base_gas * random.uniform(0.9, 1.1), 2)

    # 计算成本 (假设单价)
    cost = round(electricity * 0.8 + water * 5.2 + gas * 3.5, 2)

    # 与基准值的偏差百分比
    deviation = round(((electricity + water * 10 + gas * 5) -
                       (base_electricity + base_water * 10 + base_gas * 5)) /
                      (base_electricity + base_water * 10 + base_gas * 5) * 100, 1)

    # 能耗预警
    if abs(deviation) > 8:
        alert = Alert(
            alert_type="energy",
            severity="critical" if abs(deviation) > 12 else "warning",
            message=f"能耗异常波动: {deviation:.1f}%",
            location="全厂"
        )
        db.session.add(alert)

    data = EnergyData(
        electricity=electricity,
        water=water,
        gas=gas,
        energy_cost=cost,
        deviation=deviation
    )
    db.session.add(data)
    db.session.commit()


def generate_safety_data():
    areas = ["冲压车间", "焊接车间", "装配车间", "仓储区", "质检区", "办公区"]

    # 先删除现有安全数据
    db.session.query(SafetyData).delete()

    for area in areas:
        score = random.randint(70, 100)
        warning = score < 80
        warning_msg = ""

        if score < 75:
            warning_msg = "存在严重安全隐患，需立即整改"
            alert = Alert(
                alert_type="safety",
                severity="critical",
                message=f"安全评分过低: {score}分，{warning_msg}",
                location=area
            )
            db.session.add(alert)
        elif score < 80:
            warning_msg = "存在安全隐患，需限期整改"
            alert = Alert(
                alert_type="safety",
                severity="warning",
                message=f"安全评分偏低: {score}分，{warning_msg}",
                location=area
            )
            db.session.add(alert)

        data = SafetyData(
            area=area,
            safety_score=score,
            warning=warning,
            warning_msg=warning_msg
        )
        db.session.add(data)

    db.session.commit()


def generate_equipment_parameters():
    # 为每个设备生成温度和压力参数数据
    for equip_id in EQUIPMENT_IDS:
        # 温度数据 (基于当前温度添加小波动)
        latest_temp = EquipmentData.query.filter_by(
            equip_id=equip_id
        ).order_by(EquipmentData.timestamp.desc()).first()

        if latest_temp:
            base_temp = latest_temp.temperature
        else:
            base_temp = random.uniform(45, 55)

        temp = round(base_temp + random.uniform(-1, 1), 1)

        # 压力数据
        latest_press = EquipmentData.query.filter_by(
            equip_id=equip_id
        ).order_by(EquipmentData.timestamp.desc()).first()

        if latest_press:
            base_press = latest_press.pressure
        else:
            base_press = random.uniform(90, 110)

        press = round(base_press + random.uniform(-2, 2), 1)

        # 保存参数数据
        temp_param = EquipmentParameter(
            equip_id=equip_id,
            parameter="temperature",
            value=temp
        )

        press_param = EquipmentParameter(
            equip_id=equip_id,
            parameter="pressure",
            value=press
        )

        db.session.add(temp_param)
        db.session.add(press_param)

    db.session.commit()


# 简单的时间序列预测函数
def predict_equipment_parameters(equip_id):
    # 预测未来12个时间点（每10分钟一个点）
    forecast_points = 12

    # 预测温度
    predict_parameter(equip_id, "temperature", 35, 65, forecast_points)

    # 预测压力
    predict_parameter(equip_id, "pressure", 80, 120, forecast_points)


def predict_parameter(equip_id, param, min_val, max_val, forecast_points):
    # 获取历史数据
    history = EquipmentParameter.query.filter_by(
        equip_id=equip_id,
        parameter=param
    ).order_by(EquipmentParameter.timestamp.desc()).limit(24).all()

    if not history:
        return

    # 提取历史值
    history_values = [item.value for item in reversed(history)]
    last_value = history_values[-1]

    # 简单预测算法：基于最后值添加趋势和随机波动
    forecast_values = []
    trend = random.uniform(-0.5, 0.5)  # 整体趋势

    for i in range(forecast_points):
        # 趋势 + 随机波动
        next_val = last_value + trend * (i + 1) + random.uniform(-2, 2)

        # 确保在合理范围内
        if next_val < min_val:
            next_val = min_val + random.uniform(0, 1)
        elif next_val > max_val:
            next_val = max_val - random.uniform(0, 1)

        forecast_values.append(round(next_val, 1))

    # 生成预测时间戳（从现在开始，每10分钟一个点）
    forecast_timestamps = []
    now = datetime.now(UTC)
    for i in range(forecast_points):
        forecast_timestamps.append(now + timedelta(minutes=10 * (i + 1)))

    # 检测异常
    anomaly_detected = False
    anomaly_indices = []
    threshold = 0.8  # 超过正常范围80%视为异常

    for i, val in enumerate(forecast_values):
        if val > max_val * threshold or val < min_val * (2 - threshold):
            anomaly_detected = True
            anomaly_indices.append(i)

    # 保存预测结果
    prediction = PredictionResult(
        equip_id=equip_id,
        parameter=param,
        forecast_values=forecast_values,
        forecast_timestamps=forecast_timestamps,
        normal_range_low=min_val,
        normal_range_high=max_val,
        anomaly_detected=anomaly_detected,
        anomaly_indices=anomaly_indices
    )

    db.session.add(prediction)
    db.session.commit()


# 检查预测异常并生成预警
def check_prediction_anomalies(equip_id):
    # 获取最新的预测结果
    predictions = PredictionResult.query.filter_by(
        equip_id=equip_id,
        anomaly_detected=True
    ).order_by(PredictionResult.timestamp.desc()).limit(2).all()  # 温度和压力各一个

    for pred in predictions:
        if pred.anomaly_detected and pred.anomaly_indices:
            # 生成预测预警
            param_name = "温度" if pred.parameter == "temperature" else "压力"
            alert = Alert(
                alert_type="prediction",
                severity="critical",
                message=f"预测{param_name}将出现异常波动，超出正常范围",
                location=equip_id
            )
            db.session.add(alert)

    db.session.commit()


# 清理旧数据
def clean_old_data():
    # 保留最近7天的数据
    seven_days_ago = datetime.now(UTC) - timedelta(days=7)

    # 删除旧的生产数据
    ProductionData.query.filter(ProductionData.timestamp < seven_days_ago).delete()

    # 每个设备保留最近100条设备状态数据
    for equip_id in EQUIPMENT_IDS:
        # 查询要保留的数据ID
        keep_ids = [item.id for item in EquipmentData.query.filter_by(
            equip_id=equip_id
        ).order_by(EquipmentData.timestamp.desc()).limit(100).all()]

        # 删除其他数据
        if keep_ids:
            EquipmentData.query.filter(
                and_(EquipmentData.equip_id == equip_id, ~EquipmentData.id.in_(keep_ids))
            ).delete()

    # 删除旧的质量数据
    QualityData.query.filter(QualityData.timestamp < seven_days_ago).delete()

    # 删除旧的能耗数据
    EnergyData.query.filter(EnergyData.timestamp < seven_days_ago).delete()

    # 删除旧的设备参数数据（保留最近1000条）
    keep_param_ids = [item.id for item in EquipmentParameter.query.order_by(
        EquipmentParameter.timestamp.desc()
    ).limit(1000).all()]

    if keep_param_ids:
        EquipmentParameter.query.filter(~EquipmentParameter.id.in_(keep_param_ids)).delete()

    # 删除旧的预测结果（保留最近24条）
    keep_pred_ids = [item.id for item in PredictionResult.query.order_by(
        PredictionResult.timestamp.desc()
    ).limit(24).all()]

    if keep_pred_ids:
        PredictionResult.query.filter(~PredictionResult.id.in_(keep_pred_ids)).delete()

    db.session.commit()


# 生成初始模拟数据
def generate_mock_data():
    # 检查是否已有数据，没有则生成
    if ProductionData.query.count() == 0:
        generate_production_data()
        generate_equipment_data()
        generate_quality_data()
        generate_material_data()
        generate_energy_data()
        generate_safety_data()

        # 生成一些历史参数数据
        for _ in range(24):  # 生成24条历史数据
            generate_equipment_parameters()
            time.sleep(1)  # 稍微延迟一下，让时间戳有差异

        # 生成初始预测
        for equip_id in EQUIPMENT_IDS:
            predict_equipment_parameters(equip_id)
            check_prediction_anomalies(equip_id)


# 后台数据生成线程
def data_generation_thread():
    while running:
        try:
            with app.app_context():
                # 生成各类数据
                generate_production_data()
                generate_equipment_data()
                generate_quality_data()
                generate_material_data()
                generate_energy_data()
                generate_safety_data()
                generate_equipment_parameters()

                # 每10分钟运行一次预测
                current_minute = datetime.now(UTC).minute
                if current_minute % 10 == 0:
                    for equip_id in EQUIPMENT_IDS:
                        predict_equipment_parameters(equip_id)
                        check_prediction_anomalies(equip_id)

                # 清理旧数据（保留最近7天）
                clean_old_data()

        except Exception as e:
            print(f"数据生成线程错误: {str(e)}")

        # 每分钟生成一次新数据
        time.sleep(60)


# 全局变量控制后台线程
running = True


# 路由定义
@app.route('/')
def index():
    return render_template('index.html')


# 处理favicon.ico请求
@app.route('/favicon.ico')
def favicon():
    return "", 204


# API路由 - 生产数据
@app.route('/api/production')
def get_production_data():
    try:
        # 获取今天的生产数据
        today = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
        data = ProductionData.query.filter(ProductionData.timestamp >= today).all()
        return jsonify([item.to_dict() for item in data])
    except Exception as e:
        print(f"生产数据API错误: {str(e)}")
        return jsonify([]), 200


# API路由 - 设备数据
@app.route('/api/equipment')
def get_equipment_data():
    try:
        # 获取最新的设备数据
        latest_data = []
        # 确保EQUIPMENT_IDS是有效的列表
        if not isinstance(EQUIPMENT_IDS, list) or len(EQUIPMENT_IDS) == 0:
            return jsonify([]), 200

        for equip_id in EQUIPMENT_IDS:
            try:
                latest = EquipmentData.query.filter_by(equip_id=equip_id).order_by(
                    EquipmentData.timestamp.desc()).first()
                if latest:
                    latest_data.append(latest.to_dict())
            except Exception as e:
                print(f"查询设备[{equip_id}]数据失败: {str(e)}")

        return jsonify(latest_data)
    except Exception as e:
        print(f"设备数据API错误: {str(e)}")
        return jsonify([]), 200


# API路由 - 设备列表
@app.route('/api/equipment_list')
def get_equipment_list():
    try:
        return jsonify(EQUIPMENT_IDS)
    except Exception as e:
        print(f"设备列表API错误: {str(e)}")
        return jsonify([]), 200


# API路由 - 质量数据
@app.route('/api/quality')
def get_quality_data():
    try:
        # 获取最近10个批次的质量数据
        data = QualityData.query.order_by(QualityData.timestamp.desc()).limit(10).all()
        return jsonify([item.to_dict() for item in data])
    except Exception as e:
        print(f"质量数据API错误: {str(e)}")
        return jsonify([]), 200


# API路由 - 物料数据
@app.route('/api/materials')
def get_materials_data():
    try:
        data = MaterialData.query.all()
        return jsonify([item.to_dict() for item in data])
    except Exception as e:
        print(f"物料数据API错误: {str(e)}")
        return jsonify([]), 200


# API路由 - 能耗数据
@app.route('/api/energy')
def get_energy_data():
    try:
        # 获取今天的能耗数据
        today = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
        latest = EnergyData.query.filter(EnergyData.timestamp >= today).order_by(EnergyData.timestamp.desc()).first()
        if latest:
            return jsonify(latest.to_dict())
        return jsonify({})
    except Exception as e:
        print(f"能耗数据API错误: {str(e)}")
        return jsonify({}), 200


# API路由 - 安全数据
@app.route('/api/safety')
def get_safety_data():
    try:
        data = SafetyData.query.all()
        return jsonify([item.to_dict() for item in data])
    except Exception as e:
        print(f"安全数据API错误: {str(e)}")
        return jsonify([]), 200


# API路由 - 预警数据（支持筛选）
@app.route('/api/alerts')
def get_alerts():
    try:
        # 获取筛选参数
        alert_type = request.args.get('type')
        severity = request.args.get('severity')
        time_range = request.args.get('time_range')
        status = request.args.get('status')

        # 基础查询
        query = Alert.query.order_by(Alert.timestamp.desc())

        # 按类型筛选
        if alert_type:
            query = query.filter(Alert.alert_type == alert_type)

        # 按级别筛选
        if severity:
            query = query.filter(Alert.severity == severity)

        # 按时间范围筛选
        if time_range:
            now = datetime.now(UTC)
            if time_range == 'today':
                start = now.replace(hour=0, minute=0, second=0, microsecond=0)
                query = query.filter(Alert.timestamp >= start)
            elif time_range == 'yesterday':
                start = (now - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
                end = now.replace(hour=0, minute=0, second=0, microsecond=0)
                query = query.filter(and_(Alert.timestamp >= start, Alert.timestamp < end))
            elif time_range == '7days':
                start = now - timedelta(days=7)
                query = query.filter(Alert.timestamp >= start)
            elif time_range == '30days':
                start = now - timedelta(days=30)
                query = query.filter(Alert.timestamp >= start)

        # 按状态筛选
        if status:
            query = query.filter(Alert.status == status)
        # 未筛选状态时默认显示未处理和处理中的预警
        elif not any([alert_type, severity, time_range]):
            query = query.filter(Alert.status.in_([AlertStatus.NEW, AlertStatus.PROCESSING]))

        # 执行查询
        alerts = query.all()
        return jsonify([alert.to_dict() for alert in alerts])
    except Exception as e:
        print(f"预警数据API错误: {str(e)}")
        return jsonify([]), 200


# API路由 - 预测数据
@app.route('/api/predictions/<equip_id>')
def get_predictions(equip_id):
    try:
        # 获取最新的温度和压力预测
        temp_pred = PredictionResult.query.filter_by(
            equip_id=equip_id, parameter='temperature'
        ).order_by(PredictionResult.timestamp.desc()).first()

        pressure_pred = PredictionResult.query.filter_by(
            equip_id=equip_id, parameter='pressure'
        ).order_by(PredictionResult.timestamp.desc()).first()

        result = {}
        if temp_pred:
            result['temperature'] = temp_pred.to_dict()
        if pressure_pred:
            result['pressure'] = pressure_pred.to_dict()

        return jsonify(result)
    except Exception as e:
        print(f"预测数据API错误: {str(e)}")
        return jsonify({}), 200


# API路由 - 处理预警
@app.route('/api/handle_alert', methods=['POST'])
def handle_alert():
    try:
        data = request.json
        alert_id = data.get('alert_id')
        handler = data.get('handler')

        if not alert_id or not handler:
            return jsonify({'status': 'error', 'message': '缺少参数'}), 400

        alert = Alert.query.get(alert_id)
        if not alert:
            return jsonify({'status': 'error', 'message': '预警不存在'}), 404

        alert.status = AlertStatus.PROCESSING
        alert.handler = handler
        alert.processed_time = datetime.now(UTC)
        db.session.commit()

        return jsonify({'status': 'success'})
    except Exception as e:
        print(f"处理预警API错误: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


# API路由 - 解决预警
@app.route('/api/resolve_alert', methods=['POST'])
def resolve_alert():
    try:
        data = request.json
        alert_id = data.get('alert_id')

        if not alert_id:
            return jsonify({'status': 'error', 'message': '缺少参数'}), 400

        alert = Alert.query.get(alert_id)
        if not alert:
            return jsonify({'status': 'error', 'message': '预警不存在'}), 404

        alert.status = AlertStatus.RESOLVED
        alert.resolved_time = datetime.now(UTC)
        db.session.commit()

        return jsonify({'status': 'success'})
    except Exception as e:
        print(f"解决预警API错误: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


# 错误处理
@app.errorhandler(500)
def internal_server_error(e):
    print(f"服务器内部错误: {str(e)}")
    return jsonify({
        'status': 'error',
        'message': '服务器内部错误'
    }), 500


@app.errorhandler(Exception)
def handle_exception(e):
    print(f"未捕获异常: {str(e)}")
    return jsonify({
        'status': 'error',
        'message': '请求处理失败'
    }), 500


if __name__ == '__main__':
    # 创建数据库表
    with app.app_context():
        db.create_all()
        generate_mock_data()

    # 启动后台数据生成线程
    thread = threading.Thread(target=data_generation_thread, daemon=True)
    thread.start()

    # 启动Flask应用，允许局域网访问
    app.run(host='0.0.0.0', port=5000, debug=False)
