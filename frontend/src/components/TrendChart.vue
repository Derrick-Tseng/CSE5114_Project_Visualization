<script setup lang="js">
import { ref, onMounted, computed } from 'vue';
import * as echarts from 'echarts';
import { getUnifiedTrendData } from '@/utils/dataLoader';

const chartDom = ref(null);
let myChart = null;
const currentType = ref('PM2.5'); 
const allCitiesData = ref([]); // 存所有原始数据
const selectedCityNames = ref([]); // 存当前勾选的城市

// 核心：加载数据
const loadChart = async (type) => {
  currentType.value = type;
  if (myChart) myChart.showLoading();

  try {
    const data = await getUnifiedTrendData(type);
    
    // 保存原始数据
    if (data && Array.isArray(data.cities)) {
      allCitiesData.value = data.cities;
      // 默认全选
      if (selectedCityNames.value.length === 0) {
        selectedCityNames.value = data.cities.map(c => c.name);
      }
      updateChart(data.years);
    }
    
    myChart.hideLoading();
  } catch (error) {
    console.error("Trend Error", error);
    myChart.hideLoading();
  }
};

// 更新图表 (只渲染选中的城市)
const updateChart = (years) => {
  if (!myChart) return;

  // 过滤数据
  const filteredSeries = allCitiesData.value.filter(c => selectedCityNames.value.includes(c.name));

  let yAxisName = 'Concentration (ug/m3)';
  let yAxisFormatter = '{value}';
  if (currentType.value === 'gdp') {
    yAxisName = 'Total GDP ($)';
    yAxisFormatter = (val) => `$${(val/1e9).toFixed(0)}B`;
  }

  const option = {
    title: { text: `Historical Trends: ${currentType.value}`, left: 'center' },
    tooltip: { trigger: 'axis' },
    grid: { left: '5%', right: '5%', bottom: '10%', containLabel: true },
    xAxis: { type: 'category', boundaryGap: false, data: years },
    yAxis: { type: 'value', name: yAxisName, axisLabel: { formatter: yAxisFormatter } },
    series: filteredSeries.map(city => ({
      name: city.name,
      type: 'line',
      showSymbol: false,
      smooth: true,
      data: city.data,
      emphasis: { focus: 'series' }
    }))
  };
  myChart.setOption(option, true);
};

// 处理 Checkbox 点击
const toggleCity = (cityName) => {
  const index = selectedCityNames.value.indexOf(cityName);
  if (index > -1) {
    selectedCityNames.value.splice(index, 1); // 取消勾选
  } else {
    selectedCityNames.value.push(cityName); // 勾选
  }
  // 重新渲染图表 (不需要重新请求后端)
  // 注意：这里需要保存 years，或者从 ECharts 实例里拿。
  // 简单起见，我们重新调一次 loadChart 里的 update 逻辑，
  // 实际优化可以把 years 存到 ref 里。这里为了代码简单直接触发重绘。
  loadChart(currentType.value); 
};

onMounted(() => {
  myChart = echarts.init(chartDom.value);
  loadChart('PM2.5');
  window.addEventListener('resize', () => myChart.resize());
});
</script>

<template>
  <div class="trend-wrapper">
    <div class="header-controls">
      <button :class="{ active: currentType === 'gdp' }" @click="loadChart('gdp')">💰 GDP</button>
      <span class="divider">|</span>
      <button :class="{ active: currentType === 'PM2.5' }" @click="loadChart('PM2.5')">PM2.5</button>
      <button :class="{ active: currentType === 'NO2' }" @click="loadChart('NO2')">NO2</button>
      <button :class="{ active: currentType === 'Ozone' }" @click="loadChart('Ozone')">Ozone</button>
    </div>

    <div class="content-area">
      <div class="city-filter">
        <h4>Select Cities</h4>
        <div class="checkbox-list">
          <label v-for="city in allCitiesData" :key="city.name" class="city-item">
            <input 
              type="checkbox" 
              :value="city.name" 
              :checked="selectedCityNames.includes(city.name)"
              @change="toggleCity(city.name)"
            >
            <span :style="{fontWeight: selectedCityNames.includes(city.name) ? 'bold' : 'normal'}">
              {{ city.name }}
            </span>
          </label>
        </div>
      </div>

      <div ref="chartDom" class="chart"></div>
    </div>
  </div>
</template>

<style scoped>
.trend-wrapper { display: flex; flex-direction: column; height: 100%; }
.header-controls { text-align: center; padding: 10px; border-bottom: 1px solid #eee; }
.header-controls button { margin: 0 5px; padding: 5px 15px; border: 1px solid #ddd; background: #fff; cursor: pointer; border-radius: 20px; }
.header-controls button.active { background: #42b983; color: white; border-color: #42b983; }

.content-area { display: flex; flex: 1; overflow: hidden; }

/* 左侧筛选栏样式 */
.city-filter { 
  width: 150px; 
  padding: 10px; 
  background: #f9f9f9; 
  border-right: 1px solid #eee; 
  overflow-y: auto; 
}
.city-filter h4 { margin-top: 0; margin-bottom: 10px; font-size: 14px; color: #333; }
.checkbox-list { display: flex; flex-direction: column; gap: 5px; }
.city-item { display: flex; align-items: center; font-size: 12px; cursor: pointer; }
.city-item input { margin-right: 8px; }

/* 图表区域 */
.chart { flex: 1; min-width: 0; }
</style>