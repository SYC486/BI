// 全局变量存储图表实例
let charts = {};

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', function() {
    // 初始化所有图表
    initCharts();

    // 加载所有数据
    loadAllData();

    // 设置定时刷新（每30秒）
    setInterval(loadAllData, 30000);

    // 预警下拉框交互
    const alertButton = document.getElementById('alert-button');
    const alertDropdown = document.getElementById('alert-dropdown');

    alertButton.addEventListener('click', function(e) {
        e.stopPropagation();
        alertDropdown.classList.toggle('hidden');
    });

    // 点击页面其他地方关闭下拉框
    document.addEventListener('click', function() {
        alertDropdown.classList.add('hidden');
    });

    // 阻止下拉框内部点击事件冒泡
    alertDropdown.addEventListener('click', function(e) {
        e.stopPropagation();
    });

    // 设备选择下拉框事件
    const equipSelect = document.getElementById('equipment-select');
    equipSelect.addEventListener('change', function() {
        loadPredictionData(this.value);
    });

    // 预警筛选事件绑定
    document.getElementById('filter-btn').addEventListener('click', filterAlerts);
    document.getElementById('reset-filter-btn').addEventListener('click', resetFilters);

    // 为筛选下拉框添加回车键触发筛选
    const filterSelects = [
        'alert-type-filter',
        'alert-severity-filter',
        'alert-time-filter',
        'alert-status-filter'
    ];

    filterSelects.forEach(id => {
        document.getElementById(id).addEventListener('keyup', function(e) {
            if (e.key === 'Enter') {
                filterAlerts();
            }
        });
    });
});

// 初始化所有图表
function initCharts() {
    // 生产进度图表
    const productionCtx = document.getElementById('production-chart').getContext('2d');
    charts.production = new Chart(productionCtx, {
        type: 'bar',
        data: {
            labels: [],
            datasets: [
                {
                    label: '计划产量',
                    data: [],
                    backgroundColor: 'rgba(22, 93, 255, 0.2)',
                    borderColor: 'rgba(22, 93, 255, 1)',
                    borderWidth: 1,
                    barPercentage: 0.6,
                },
                {
                    label: '实际产量',
                    data: [],
                    backgroundColor: 'rgba(22, 93, 255, 0.8)',
                    borderColor: 'rgba(22, 93, 255, 1)',
                    borderWidth: 1,
                    barPercentage: 0.6,
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top',
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            let label = context.dataset.label || '';
                            if (label) {
                                label += ': ';
                            }
                            if (context.parsed.y !== null) {
                                label += context.parsed.y + ' 件';
                            }
                            return label;
                        }
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: '产量 (件)'
                    }
                }
            }
        }
    });

    // 质量控制图表
    const qualityCtx = document.getElementById('quality-chart').getContext('2d');
    charts.quality = new Chart(qualityCtx, {
        type: 'bar',
        data: {
            labels: [],
            datasets: [
                {
                    label: '合格数量',
                    data: [],
                    backgroundColor: 'rgba(82, 196, 26, 0.7)',
                    borderColor: 'rgba(82, 196, 26, 1)',
                    borderWidth: 1,
                    barPercentage: 0.6,
                },
                {
                    label: '不合格数量',
                    data: [],
                    backgroundColor: 'rgba(255, 77, 79, 0.7)',
                    borderColor: 'rgba(255, 77, 79, 1)',
                    borderWidth: 1,
                    barPercentage: 0.6,
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top',
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            let label = context.dataset.label || '';
                            if (label) {
                                label += ': ';
                            }
                            if (context.parsed.y !== null) {
                                label += context.parsed.y + ' 件';
                            }
                            return label;
                        }
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: '数量 (件)'
                    }
                }
            }
        }
    });

    // 物料库存图表
    const materialsCtx = document.getElementById('materials-stock-chart').getContext('2d');
    charts.materials = new Chart(materialsCtx, {
        type: 'bar',
        data: {
            labels: [],
            datasets: [
                {
                    label: '当前库存',
                    data: [],
                    backgroundColor: 'rgba(24, 144, 255, 0.7)',
                    borderColor: 'rgba(24, 144, 255, 1)',
                    borderWidth: 1,
                    barPercentage: 0.6,
                },
                {
                    label: '安全库存',
                    data: [],
                    backgroundColor: 'rgba(250, 173, 20, 0.3)',
                    borderColor: 'rgba(250, 173, 20, 1)',
                    borderWidth: 1,
                    barPercentage: 0.6,
                    barPercentage: 0.6,
                    type: 'line',
                    fill: false,
                    pointRadius: 3,
                    pointBackgroundColor: 'rgba(250, 173, 20, 1)'
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top',
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: '库存数量'
                    }
                }
            }
        }
    });

    // 能耗图表
    const energyCtx = document.getElementById('energy-chart').getContext('2d');
    charts.energy = new Chart(energyCtx, {
        type: 'doughnut',
        data: {
            labels: ['电力', '水资源', '燃气'],
            datasets: [{
                data: [0, 0, 0],
                backgroundColor: [
                    'rgba(22, 93, 255, 0.7)',
                    'rgba(54, 207, 201, 0.7)',
                    'rgba(250, 173, 20, 0.7)'
                ],
                borderColor: [
                    'rgba(22, 93, 255, 1)',
                    'rgba(54, 207, 201, 1)',
                    'rgba(250, 173, 20, 1)'
                ],
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'right',
                }
            },
            cutout: '60%'
        }
    });

    // 安全评分图表
    const safetyCtx = document.getElementById('safety-chart').getContext('2d');
    charts.safety = new Chart(safetyCtx, {
        type: 'radar',
        data: {
            labels: [],
            datasets: [{
                label: '安全评分',
                data: [],
                backgroundColor: 'rgba(82, 196, 26, 0.2)',
                borderColor: 'rgba(82, 196, 26, 1)',
                pointBackgroundColor: 'rgba(82, 196, 26, 1)',
                pointBorderColor: '#fff',
                pointHoverBackgroundColor: '#fff',
                pointHoverBorderColor: 'rgba(82, 196, 26, 1)'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                r: {
                    angleLines: {
                        display: true
                    },
                    suggestedMin: 70,
                    suggestedMax: 100
                }
            }
        }
    });

    // 温度预测图表
    const tempCtx = document.getElementById('temperature-forecast-chart').getContext('2d');
    charts.temperature = new Chart(tempCtx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [
                {
                    label: '历史数据',
                    data: [],
                    borderColor: 'rgba(22, 93, 255, 1)',
                    backgroundColor: 'rgba(22, 93, 255, 0.1)',
                    borderWidth: 2,
                    fill: false,
                    tension: 0.1
                },
                {
                    label: '预测数据',
                    data: [],
                    borderColor: 'rgba(255, 77, 79, 1)',
                    borderWidth: 2,
                    borderDash: [5, 5],
                    fill: false,
                    tension: 0.1,
                    pointRadius: 3
                },
                {
                    label: '正常范围上限',
                    data: [],
                    borderColor: 'rgba(250, 173, 20, 0.7)',
                    borderWidth: 1,
                    borderDash: [3, 3],
                    fill: false,
                    pointRadius: 0
                },
                {
                    label: '正常范围下限',
                    data: [],
                    borderColor: 'rgba(250, 173, 20, 0.7)',
                    borderWidth: 1,
                    borderDash: [3, 3],
                    fill: false,
                    pointRadius: 0
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top',
                },
                tooltip: {
                    mode: 'index',
                    intersect: false
                }
            },
            scales: {
                x: {
                    title: {
                        display: true,
                        text: '时间'
                    },
                    ticks: {
                        maxRotation: 45,
                        minRotation: 45
                    }
                },
                y: {
                    title: {
                        display: true,
                        text: '温度 (°C)'
                    }
                }
            }
        }
    });

    // 压力预测图表
    const pressureCtx = document.getElementById('pressure-forecast-chart').getContext('2d');
    charts.pressure = new Chart(pressureCtx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [
                {
                    label: '历史数据',
                    data: [],
                    borderColor: 'rgba(22, 93, 255, 1)',
                    backgroundColor: 'rgba(22, 93, 255, 0.1)',
                    borderWidth: 2,
                    fill: false,
                    tension: 0.1
                },
                {
                    label: '预测数据',
                    data: [],
                    borderColor: 'rgba(255, 77, 79, 1)',
                    borderWidth: 2,
                    borderDash: [5, 5],
                    fill: false,
                    tension: 0.1,
                    pointRadius: 3
                },
                {
                    label: '正常范围上限',
                    data: [],
                    borderColor: 'rgba(250, 173, 20, 0.7)',
                    borderWidth: 1,
                    borderDash: [3, 3],
                    fill: false,
                    pointRadius: 0
                },
                {
                    label: '正常范围下限',
                    data: [],
                    borderColor: 'rgba(250, 173, 20, 0.7)',
                    borderWidth: 1,
                    borderDash: [3, 3],
                    fill: false,
                    pointRadius: 0
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top',
                },
                tooltip: {
                    mode: 'index',
                    intersect: false
                }
            },
            scales: {
                x: {
                    title: {
                        display: true,
                        text: '时间'
                    },
                    ticks: {
                        maxRotation: 45,
                        minRotation: 45
                    }
                },
                y: {
                    title: {
                        display: true,
                        text: '压力 (Pa)'
                    }
                }
            }
        }
    });
}

// 加载所有数据
function loadAllData() {
    loadProductionData();
    loadEquipmentData();
    loadQualityData();
    loadMaterialsData();
    loadEnergyData();
    loadSafetyData();
    loadAlertsData();
    loadEquipmentList();

    // 更新最后更新时间
    const now = new Date();
    document.getElementById('last-update').textContent = `最后更新: ${now.toLocaleTimeString()}`;
}

// 加载设备列表
function loadEquipmentList() {
    fetch('/api/equipment_list')
        .then(response => {
            if (!response.ok) throw new Error('设备列表加载失败');
            return response.json();
        })
        .then(equipmentIds => {
            // 确保是数组
            if (!Array.isArray(equipmentIds)) equipmentIds = [];

            const select = document.getElementById('equipment-select');
            select.innerHTML = '';

            equipmentIds.forEach(equipId => {
                const option = document.createElement('option');
                option.value = equipId;
                option.textContent = equipId;
                select.appendChild(option);
            });

            // 加载第一个设备的预测数据
            if (equipmentIds.length > 0) {
                loadPredictionData(equipmentIds[0]);
            }
        })
        .catch(error => console.error('Error loading equipment list:', error));
}

// 加载预测数据
function loadPredictionData(equipId) {
    fetch(`/api/predictions/${equipId}`)
        .then(response => {
            if (!response.ok) throw new Error('预测数据加载失败');
            return response.json();
        })
        .then(data => {
            // 确保data是对象
            if (typeof data !== 'object' || data === null) data = {};

            // 更新温度预测图表
            if (data.temperature) {
                updateForecastChart(
                    charts.temperature,
                    data.temperature,
                    document.getElementById('temperature-anomalies'),
                    '温度',
                    '°C'
                );
            }

            // 更新压力预测图表
            if (data.pressure) {
                updateForecastChart(
                    charts.pressure,
                    data.pressure,
                    document.getElementById('pressure-anomalies'),
                    '压力',
                    'Pa'
                );
            }
        })
        .catch(error => console.error(`Error loading predictions for ${equipId}:`, error));
}

// 更新预测图表
function updateForecastChart(chart, predictionData, anomalyElement, paramName, unit) {
    // 确保predictionData有效
    if (!predictionData || !predictionData.forecast_values || !predictionData.forecast_timestamps) {
        anomalyElement.innerHTML = '<div class="text-dark-2"><i class="fa fa-info-circle mr-1"></i>暂无预测数据</div>';
        return;
    }

    // 准备数据
    const forecastValues = predictionData.forecast_values;
    const forecastTimestamps = predictionData.forecast_timestamps.map(ts => {
        const date = new Date(ts);
        return `${date.getHours()}:${date.getMinutes().toString().padStart(2, '0')}`;
    });

    // 正常范围数据（与预测数据长度相同）
    const normalHigh = Array(forecastValues.length).fill(predictionData.normal_range_high);
    const normalLow = Array(forecastValues.length).fill(predictionData.normal_range_low);

    // 合并历史数据和预测数据
    const historyCount = 5;
    const allValues = [...forecastValues.slice(0, historyCount), ...forecastValues];
    const allTimestamps = [...forecastTimestamps.slice(0, historyCount), ...forecastTimestamps];

    // 分割历史数据和预测数据
    const historyValues = allValues.slice(0, historyCount);
    const predValues = allValues.slice(historyCount);
    const historyLabels = allTimestamps.slice(0, historyCount);
    const predLabels = allTimestamps.slice(historyCount);

    // 更新图表数据
    chart.data.labels = [...historyLabels, ...predLabels];
    chart.data.datasets[0].data = [...historyValues, ...Array(predValues.length).fill(null)];
    chart.data.datasets[1].data = [...Array(historyValues.length).fill(null), ...predValues];
    chart.data.datasets[2].data = [...Array(historyValues.length).fill(null), ...normalHigh];
    chart.data.datasets[3].data = [...Array(historyValues.length).fill(null), ...normalLow];
    chart.update();

    // 更新异常提示
    if (predictionData.anomaly_detected && predictionData.anomaly_indices && predictionData.anomaly_indices.length > 0) {
        let anomalyHtml = '<div class="text-danger"><i class="fa fa-exclamation-circle mr-1"></i>检测到异常预测：</div>';
        predictionData.anomaly_indices.forEach(idx => {
            if (predLabels[idx] !== undefined && predValues[idx] !== undefined) {
                const time = predLabels[idx];
                const value = predValues[idx].toFixed(1);
                anomalyHtml += `<div class="mt-1"><i class="fa fa-circle text-xs text-danger mr-1"></i>${time}: ${value}${unit}</div>`;
            }
        });
        anomalyElement.innerHTML = anomalyHtml;
    } else {
        anomalyElement.innerHTML = '<div class="text-success"><i class="fa fa-check-circle mr-1"></i>未检测到异常预测</div>';
    }
}

// 加载生产数据
function loadProductionData() {
    fetch('/api/production')
        .then(response => {
            if (!response.ok) throw new Error('生产数据加载失败');
            return response.json();
        })
        .then(data => {
            // 确保是数组
            if (!Array.isArray(data)) data = [];

            // 更新生产进度图表
            const labels = data.map(item => item.line_id || '未知生产线');
            const planData = data.map(item => item.plan_quantity || 0);
            const actualData = data.map(item => item.actual_quantity || 0);

            charts.production.data.labels = labels;
            charts.production.data.datasets[0].data = planData;
            charts.production.data.datasets[1].data = actualData;
            charts.production.update();

            // 计算平均达成率
            const totalPlan = planData.reduce((sum, val) => sum + val, 0);
            const totalActual = actualData.reduce((sum, val) => sum + val, 0);
            const avgRate = totalPlan > 0 ? (totalActual / totalPlan) * 100 : 0;

            // 更新概览卡片
            document.getElementById('production-rate').textContent = `${avgRate.toFixed(1)}%`;
            document.getElementById('production-progress').style.width = `${avgRate}%`;

            // 根据达成率设置颜色
            const progressBar = document.getElementById('production-progress');
            progressBar.classList.remove('bg-primary', 'bg-warning', 'bg-danger');
            if (avgRate < 50) {
                progressBar.classList.add('bg-danger');
            } else if (avgRate < 70) {
                progressBar.classList.add('bg-warning');
            } else {
                progressBar.classList.add('bg-primary');
            }
        })
        .catch(error => console.error('Error loading production data:', error));
}

// 加载设备数据
function loadEquipmentData() {
    fetch('/api/equipment')
        .then(response => {
            // 无论HTTP状态如何，都尝试解析为JSON
            return response.json().catch(() => []);
        })
        .then(data => {
            // 强制确保data是数组
            if (!Array.isArray(data)) {
                console.warn("设备数据不是数组，已自动转换为空数组");
                data = [];
            }

            // 处理空数据场景
            if (data.length === 0) {
                document.getElementById('equipment-status-list').innerHTML =
                    '<div class="p-4 text-center text-dark-2">暂无设备数据</div>';
                document.getElementById('oee-average').textContent = '0%';
                document.getElementById('oee-progress').style.width = '0%';
                return;
            }

            // 计算平均OEE
            const oeeValues = data.map(item => item.oee || 0);
            const avgOee = oeeValues.length > 0
                ? (oeeValues.reduce((sum, val) => sum + val, 0) / oeeValues.length)
                : 0;

            // 更新概览卡片
            document.getElementById('oee-average').textContent = `${avgOee.toFixed(1)}%`;
            document.getElementById('oee-progress').style.width = `${avgOee}%`;

            // 更新设备状态列表
            const equipmentList = document.getElementById('equipment-status-list');
            equipmentList.innerHTML = '';

            data.forEach(item => {
                // 容错处理
                const equipId = item.equip_id || '未知设备';
                const status = item.status || 'unknown';
                const temperature = item.temperature !== undefined ? item.temperature.toFixed(1) : '--';
                const pressure = item.pressure !== undefined ? item.pressure.toFixed(1) : '--';
                const oee = item.oee !== undefined ? item.oee.toFixed(1) : '0';
                const warning = item.warning || false;
                const warningMsg = item.warning_msg || '';

                // 状态样式映射
                const statusMap = {
                    'running': { class: 'bg-success/10 text-success', text: '运行中' },
                    'stopped': { class: 'bg-danger/10 text-danger', text: '已停机' },
                    'maintenance': { class: 'bg-warning/10 text-warning', text: '维护中' },
                    'unknown': { class: 'bg-dark-2/10 text-dark-2', text: '未知' }
                };
                const statusInfo = statusMap[status] || statusMap['unknown'];

                // 创建设备项
                const equipItem = document.createElement('div');
                equipItem.className = `p-3 bg-light-1 rounded-lg flex justify-between items-center ${warning ? 'border-l-4 border-warning' : ''}`;
                equipItem.innerHTML = `
                    <div>
                        <div class="font-medium">${equipId}</div>
                        <div class="text-sm text-dark-2 mt-1">
                            <span>温度: ${temperature}°C | </span>
                            <span>压力: ${pressure}Pa | </span>
                            <span>OEE: ${oee}%</span>
                        </div>
                        ${warning ? `<div class="text-xs text-warning mt-1"><i class="fa fa-exclamation-circle mr-1"></i>${warningMsg}</div>` : ''}
                    </div>
                    <span class="px-2 py-1 rounded-full text-xs font-medium ${statusInfo.class}">${statusInfo.text}</span>
                `;
                equipmentList.appendChild(equipItem);
            });
        })
        .catch(error => {
            console.error('Error loading equipment data:', error);
            document.getElementById('equipment-status-list').innerHTML =
                '<div class="p-4 text-center text-danger">加载设备数据失败，请检查网络</div>';
        });
}

// 加载质量数据
function loadQualityData() {
    fetch('/api/quality')
        .then(response => {
            if (!response.ok) throw new Error('质量数据加载失败');
            return response.json();
        })
        .then(data => {
            // 确保是数组
            if (!Array.isArray(data)) data = [];

            // 更新质量控制图表
            const labels = data.map(item => item.batch_id || '未知批次');
            const passData = data.map(item => item.pass_quantity || 0);
            const failData = data.map(item => item.fail_quantity || 0);

            charts.quality.data.labels = labels;
            charts.quality.data.datasets[0].data = passData;
            charts.quality.data.datasets[1].data = failData;
            charts.quality.update();

            // 计算总合格率
            const totalPass = passData.reduce((sum, val) => sum + val, 0);
            const totalFail = failData.reduce((sum, val) => sum + val, 0);
            const total = totalPass + totalFail;
            const passRate = total > 0 ? (totalPass / total) * 100 : 0;

            // 更新概览卡片
            document.getElementById('pass-rate').textContent = `${passRate.toFixed(1)}%`;
            document.getElementById('pass-progress').style.width = `${passRate}%`;

            // 统计缺陷类型
            let appearance = 0, size = 0, performance = 0;

            data.forEach(item => {
                try {
                    if (item.defect_types) {
                        // 处理单引号转双引号的问题
                        const defectsStr = item.defect_types.replace(/'/g, '"');
                        const defects = JSON.parse(defectsStr);
                        appearance += defects['外观不良'] || 0;
                        size += defects['尺寸超差'] || 0;
                        performance += defects['性能不达标'] || 0;
                    }
                } catch (e) {
                    console.error('Error parsing defect types:', e);
                }
            });

            document.getElementById('defect-appearance').textContent = appearance;
            document.getElementById('defect-size').textContent = size;
            document.getElementById('defect-performance').textContent = performance;
        })
        .catch(error => console.error('Error loading quality data:', error));
}

// 加载物料数据
function loadMaterialsData() {
    fetch('/api/materials')
        .then(response => {
            if (!response.ok) throw new Error('物料数据加载失败');
            return response.json();
        })
        .then(data => {
            // 确保是数组
            if (!Array.isArray(data)) data = [];

            // 更新物料库存图表
            const labels = data.map(item => item.name || '未知物料');
            const currentStock = data.map(item => item.current_stock || 0);
            const safetyStock = data.map(item => item.safety_stock || 0);

            charts.materials.data.labels = labels;
            charts.materials.data.datasets[0].data = currentStock;
            charts.materials.data.datasets[1].data = safetyStock;
            charts.materials.update();

            // 更新物料表格
            const tableBody = document.getElementById('materials-table-body');
            tableBody.innerHTML = '';

            data.forEach(item => {
                const statusClass = item.warning ? 'text-danger font-medium' : 'text-success font-medium';
                const statusText = item.warning ? '库存不足' : '正常';

                const row = document.createElement('tr');
                row.className = item.warning ? 'bg-danger/5' : '';
                row.innerHTML = `
                    <td class="py-3 whitespace-nowrap">${item.material_id || '未知ID'}</td>
                    <td class="py-3 whitespace-nowrap">${item.name || '未知物料'}</td>
                    <td class="py-3 whitespace-nowrap">${item.current_stock || 0}</td>
                    <td class="py-3 whitespace-nowrap">${item.safety_stock || 0}</td>
                    <td class="py-3 whitespace-nowrap">
                        <span class="${statusClass}">${statusText}</span>
                    </td>
                `;

                tableBody.appendChild(row);
            });
        })
        .catch(error => console.error('Error loading materials data:', error));
}

// 加载能耗数据
function loadEnergyData() {
    fetch('/api/energy')
        .then(response => {
            if (!response.ok) throw new Error('能耗数据加载失败');
            return response.json();
        })
        .then(data => {
            // 确保是对象
            if (typeof data !== 'object' || data === null) data = {};

            // 更新能耗图表
            charts.energy.data.datasets[0].data = [
                data.electricity || 0,
                data.water || 0,
                data.gas || 0
            ];
            charts.energy.update();

            // 更新能耗数据展示
            document.getElementById('electricity-value').textContent = `${(data.electricity || 0).toFixed(2)} kWh`;
            document.getElementById('water-value').textContent = `${(data.water || 0).toFixed(2)} m³`;
            document.getElementById('gas-value').textContent = `${(data.gas || 0).toFixed(2)} m³`;
            document.getElementById('energy-cost').textContent = `¥${(data.energy_cost || 0).toFixed(2)}`;

            // 更新能耗趋势
            updateTrendIndicator('electricity-trend', data.deviation || 0);
            updateTrendIndicator('water-trend', data.deviation || 0);
            updateTrendIndicator('gas-trend', data.deviation || 0);

            // 更新日期
            const date = data.timestamp ? new Date(data.timestamp) : new Date();
            document.getElementById('energy-date').textContent = `${date.toLocaleDateString()}`;
        })
        .catch(error => console.error('Error loading energy data:', error));
}

// 更新趋势指示器
function updateTrendIndicator(elementId, deviation) {
    const element = document.getElementById(elementId);
    if (deviation > 0) {
        element.innerHTML = `<span class="text-danger"><i class="fa fa-arrow-up mr-1"></i>${Math.abs(deviation).toFixed(1)}%</span>`;
    } else if (deviation < 0) {
        element.innerHTML = `<span class="text-success"><i class="fa fa-arrow-down mr-1"></i>${Math.abs(deviation).toFixed(1)}%</span>`;
    } else {
        element.innerHTML = `<span class="text-dark-2"><i class="fa fa-minus mr-1"></i>0%</span>`;
    }
}

// 加载安全数据
function loadSafetyData() {
    fetch('/api/safety')
        .then(response => {
            if (!response.ok) throw new Error('安全数据加载失败');
            return response.json();
        })
        .then(data => {
            // 确保是数组
            if (!Array.isArray(data)) data = [];

            // 更新安全雷达图
            const labels = data.map(item => item.area || '未知区域');
            const scores = data.map(item => item.safety_score || 0);

            charts.safety.data.labels = labels;
            charts.safety.data.datasets[0].data = scores;
            charts.safety.update();

            // 更新安全区域列表
            const safetyAreas = document.getElementById('safety-areas');
            safetyAreas.innerHTML = '';

            // 更新安全预警列表
            const safetyAlerts = document.getElementById('safety-alerts');
            safetyAlerts.innerHTML = '';
            let hasAlerts = false;

            data.forEach(item => {
                // 区域安全评分
                const scoreClass = item.safety_score < 75 ? 'text-danger'
                    : item.safety_score < 85 ? 'text-warning'
                    : 'text-success';

                const areaItem = document.createElement('div');
                areaItem.className = 'flex justify-between items-center';
                areaItem.innerHTML = `
                    <span class="text-sm">${item.area || '未知区域'}</span>
                    <span class="font-medium ${scoreClass}">${item.safety_score || 0}分</span>
                `;
                safetyAreas.appendChild(areaItem);

                // 安全预警
                if (item.warning) {
                    hasAlerts = true;
                    const alertItem = document.createElement('div');
                    alertItem.className = 'p-2 bg-danger/10 rounded text-sm text-danger';
                    alertItem.innerHTML = `
                        <div class="flex items-start">
                            <i class="fa fa-exclamation-circle mt-0.5 mr-2"></i>
                            <span>${item.area || '未知区域'}: ${item.warning_msg || '存在安全隐患'}</span>
                        </div>
                    `;
                    safetyAlerts.appendChild(alertItem);
                }
            });

            // 如果没有安全预警
            if (!hasAlerts) {
                const noAlertItem = document.createElement('div');
                noAlertItem.className = 'p-2 text-sm text-dark-2 text-center';
                noAlertItem.textContent = '暂无安全预警';
                safetyAlerts.appendChild(noAlertItem);
            }
        })
        .catch(error => console.error('Error loading safety data:', error));
}

// 加载预警数据
function loadAlertsData() {
    fetch('/api/alerts')
        .then(response => {
            if (!response.ok) throw new Error('预警数据加载失败');
            return response.json();
        })
        .then(data => {
            // 确保是数组
            if (!Array.isArray(data)) data = [];

            updateAlertsTable(data);
            updateAlertCounts(data);
        })
        .catch(error => console.error('Error loading alerts data:', error));
}

// 筛选预警数据
function filterAlerts() {
    // 获取筛选条件
    const type = document.getElementById('alert-type-filter').value;
    const severity = document.getElementById('alert-severity-filter').value;
    const timeRange = document.getElementById('alert-time-filter').value;
    const status = document.getElementById('alert-status-filter').value;

    // 构建查询参数
    const params = new URLSearchParams();
    if (type) params.append('type', type);
    if (severity) params.append('severity', severity);
    if (timeRange) params.append('time_range', timeRange);
    if (status) params.append('status', status);

    // 发送筛选请求
    fetch(`/api/alerts?${params.toString()}`)
        .then(response => {
            if (!response.ok) throw new Error('筛选预警失败');
            return response.json();
        })
        .then(data => {
            // 确保是数组
            if (!Array.isArray(data)) data = [];

            updateAlertsTable(data);
            updateAlertCounts(data);
        })
        .catch(error => console.error('筛选预警失败:', error));
}

// 重置筛选条件
function resetFilters() {
    // 清空所有筛选条件
    document.getElementById('alert-type-filter').value = '';
    document.getElementById('alert-severity-filter').value = '';
    document.getElementById('alert-time-filter').value = '';
    document.getElementById('alert-status-filter').value = '';

    // 重新加载所有数据
    loadAlertsData();
}

// 更新预警表格
function updateAlertsTable(alerts) {
    const tableBody = document.getElementById('alerts-table-body');
    if (alerts.length === 0) {
        tableBody.innerHTML = `
            <tr>
                <td colspan="6" class="py-8 text-center text-gray-500">
                    没有符合条件的预警信息
                </td>
            </tr>
        `;
        return;
    }

    tableBody.innerHTML = '';
    alerts.forEach(alert => {
        const severityClass = alert.severity === 'critical' ? 'bg-danger/10 text-danger' : 'bg-warning/10 text-warning';
        const severityText = alert.severity === 'critical' ? '紧急' : '警告';

        const typeText = alert.alert_type === 'production' ? '生产'
            : alert.alert_type === 'equipment' ? '设备'
            : alert.alert_type === 'quality' ? '质量'
            : alert.alert_type === 'material' ? '物料'
            : alert.alert_type === 'energy' ? '能耗'
            : alert.alert_type === 'safety' ? '安全'
            : alert.alert_type === 'prediction' ? '预测'
            : '其他';

        const typeBadge = alert.alert_type === 'prediction' ?
            '<span class="ml-2 px-1.5 py-0.5 bg-primary/80 text-white text-xs rounded">预测</span>' : '';

        // 处理按钮状态（已解决的预警禁用按钮）
        const isResolved = alert.status === 'resolved';
        const handleBtnDisabled = isResolved ? 'disabled opacity-50 cursor-not-allowed' : '';
        const resolveBtnDisabled = isResolved ? 'disabled opacity-50 cursor-not-allowed' : '';

        const row = document.createElement('tr');
        row.innerHTML = `
            <td class="py-3 whitespace-nowrap">${alert.timestamp ? new Date(alert.timestamp).toLocaleString() : ''}</td>
            <td class="py-3 whitespace-nowrap">${typeText}${typeBadge}</td>
            <td class="py-3 whitespace-nowrap">
                <span class="alert-badge ${severityClass}">${severityText}</span>
            </td>
            <td class="py-3">${alert.message || ''}</td>
            <td class="py-3 whitespace-nowrap">${alert.location || ''}</td>
            <td class="py-3 whitespace-nowrap">
                <button onclick="handleAlert(${alert.id})" class="text-sm px-3 py-1 bg-primary text-white rounded-full mr-2 ${handleBtnDisabled}">
                    处理
                </button>
                <button onclick="resolveAlert(${alert.id})" class="text-sm px-3 py-1 bg-success text-white rounded-full ${resolveBtnDisabled}">
                    解决
                </button>
            </td>
        `;

        tableBody.appendChild(row);
    });
}

// 更新预警计数
function updateAlertCounts(alerts) {
    document.getElementById('active-alerts').textContent = alerts.length;
    const criticalAlerts = alerts.filter(alert => alert.severity === 'critical').length;
    const warningAlerts = alerts.length - criticalAlerts;
    document.getElementById('critical-alerts').textContent = `${criticalAlerts} 个紧急`;
    document.getElementById('warning-alerts').textContent = `${warningAlerts} 个警告`;
    document.getElementById('alert-count').textContent = alerts.length;

    // 更新预警下拉框
    const alertList = document.getElementById('alert-list');
    if (alerts.length === 0) {
        alertList.innerHTML = `
            <div class="px-4 py-3 text-center text-gray-500">
                暂无预警信息
            </div>
        `;
    } else {
        alertList.innerHTML = '';
        alerts.slice(0, 5).forEach(alert => {
            const severityClass = alert.severity === 'critical' ? 'bg-danger text-white' : 'bg-warning text-white';
            const iconClass = alert.severity === 'critical' ? 'fa-exclamation-circle' : 'fa-exclamation-triangle';
            const typeBadge = alert.alert_type === 'prediction' ?
                '<span class="ml-2 px-1.5 py-0.5 bg-primary/80 text-white text-xs rounded">预测</span>' : '';

            const alertItem = document.createElement('div');
            alertItem.className = 'px-4 py-3 hover:bg-gray-50 transition-colors';
            alertItem.innerHTML = `
                <div class="flex justify-between items-start">
                    <div>
                        <div class="text-sm font-medium">${alert.message || ''}${typeBadge}</div>
                        <div class="text-xs text-dark-2 mt-1">
                            <span>${alert.location || ''} | </span>
                            <span>${alert.timestamp ? new Date(alert.timestamp).toLocaleString() : ''}</span>
                        </div>
                    </div>
                    <span class="alert-badge ${severityClass}">
                        <i class="fa ${iconClass} mr-1"></i>${alert.severity === 'critical' ? '紧急' : '警告'}
                    </span>
                </div>
            `;

            alertList.appendChild(alertItem);
        });
    }
}

// 处理预警
function handleAlert(alertId) {
    const handler = prompt('请输入处理人姓名:');
    if (!handler) return;

    fetch('/api/handle_alert', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ alert_id: alertId, handler: handler })
    })
    .then(response => response.json())
    .then(data => {
        if (data.status === 'success') {
            alert('预警已标记为处理中');
            filterAlerts(); // 刷新当前筛选结果
        } else {
            alert('操作失败: ' + (data.message || '未知错误'));
        }
    })
    .catch(error => {
        console.error('Error handling alert:', error);
        alert('处理预警时发生错误');
    });
}

// 解决预警
function resolveAlert(alertId) {
    if (confirm('确定已解决此预警吗?')) {
        fetch('/api/resolve_alert', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ alert_id: alertId })
        })
        .then(response => response.json())
        .then(data => {
            if (data.status === 'success') {
                alert('预警已标记为已解决');
                filterAlerts(); // 刷新当前筛选结果
            } else {
                alert('操作失败: ' + (data.message || '未知错误'));
            }
        })
        .catch(error => {
            console.error('Error resolving alert:', error);
            alert('解决预警时发生错误');
        });
    }
}
