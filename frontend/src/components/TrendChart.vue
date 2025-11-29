<script setup lang="js">
import { ref, onMounted } from 'vue';
import * as echarts from 'echarts';
// 引入我们在 dataLoader 里写好的通用获取趋势数据的函数
import { getUnifiedTrendData } from '@/utils/dataLoader';

const chartDom = ref(null);
let myChart = null;
const currentType = ref('PM2.5'); // 默认选中的类型

// 核心：加载数据并画图
const loadChart = async (type) => {
  currentType.value = type;
  if (myChart) myChart.showLoading();

  try {
    // 1. 调用 dataLoader (它会去请求后端的 /api/trends)
    const data = await getUnifiedTrendData(type);

    myChart.hideLoading();

    // 2. 根据是 GDP 还是 污染物，调整一下 Y 轴的单位显示
    let yAxisName = 'Concentration (ug/m3)';
    let yAxisFormatter = '{value}';
    
    if (type === 'gdp') {
      yAxisName = 'Total GDP ($)';
      // 把 GDP 格式化为 Billion (十亿)，不然零太多了
      yAxisFormatter = (value) => `$${(value / 1000000000).toFixed(0)}B`;
    }

    // 3. 配置 ECharts
    const option = {
      title: {
        text: `Historical Trends: ${type.toUpperCase()}`,
        left: 'center'
      },
      tooltip: {
        trigger: 'axis'
      },
      legend: {
        // 提取所有城市名字作为图例
        data: data.cities.map(c => c.name),
        bottom: 0,
        type: 'scroll' // 城市比较多，图例可以横向滚动
      },
      grid: {
        left: '5%',
        right: '5%',
        bottom: '15%',
        containLabel: true
      },
      xAxis: {
        type: 'category',
        boundaryGap: false,
        data: data.years // X轴：年份
      },
      yAxis: {
        type: 'value',
        name: yAxisName,
        axisLabel: {
          formatter: yAxisFormatter
        }
      },
      // 把后端返回的 cities 数组直接喂给 ECharts
      // 后端格式: [{name: 'New York', data: [...]}, ...]
      series: data.cities.map(city => ({
        name: city.name,
        type: 'line',
        showSymbol: false, // 隐藏折线上的小圆点，让线条更流畅
        smooth: true,      // 让线条变得圆滑
        data: city.data
      }))
    };

    myChart.setOption(option, true); // true 表示不合并，彻底重绘

  } catch (error) {
    console.error("趋势图加载失败:", error);
    myChart.hideLoading();
  }
};

onMounted(() => {
  myChart = echarts.init(chartDom.value);
  // 页面加载时，默认显示 PM2.5
  loadChart('PM2.5');
  // 监听窗口大小变化，图表自动适应
  window.addEventListener('resize', () => myChart.resize());
});
</script>

<template>
  <div class="trend-wrapper">
    <div class="controls">
      <span class="label">Economic:</span>
      <button 
        :class="{ active: currentType === 'gdp' }" 
        @click="loadChart('gdp')">💰 GDP</button>
      
      <span class="divider">|</span>
      
      <span class="label">Pollutant:</span>
      <button :class="{ active: currentType === 'PM2.5' }" @click="loadChart('PM2.5')">PM2.5</button>
      <button :class="{ active: currentType === 'NO2' }" @click="loadChart('NO2')">NO2</button>
      <button :class="{ active: currentType === 'Ozone' }" @click="loadChart('Ozone')">Ozone</button>
    </div>

    <div ref="chartDom" class="chart"></div>
  </div>
</template>

<style scoped>
.trend-wrapper {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.controls {
  text-align: right;
  padding-bottom: 10px;
  background-color: #fff;
}

.label {
  font-weight: bold;
  color: #666;
  font-size: 0.9em;
  margin-right: 5px;
}

.divider {
  margin: 0 15px;
  color: #ddd;
}

button {
  margin-left: 8px;
  padding: 5px 12px;
  border: 1px solid #ddd;
  background: white;
  cursor: pointer;
  border-radius: 20px; /* 圆角按钮 */
  transition: all 0.3s;
  font-size: 0.85em;
}

button:hover {
  background-color: #f0f0f0;
}

/* 选中状态的样式 */
button.active {
  background: #42b983;
  color: white;
  border-color: #42b983;
  box-shadow: 0 2px 5px rgba(66, 185, 131, 0.3);
}

.chart {
  flex: 1;
  min-height: 300px;
}
</style>