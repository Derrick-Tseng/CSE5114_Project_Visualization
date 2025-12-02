<script setup lang="js">
import { ref, onMounted, watch } from 'vue';
import * as echarts from 'echarts';
import { getCityDetailData } from '@/utils/dataLoader';

const props = defineProps({
  city: { type: String, required: true }
});

const chartDom = ref(null);
let myChart = null;
let cachedData = null;

// English Modes
const currentMode = ref('summary'); 
const modes = [
  { label: '📊 Overview', value: 'summary' },
  { label: '📉 EKC Analysis', value: 'ekc' },
  { label: '👥 Demographics', value: 'demographics' },
  { label: '🌫️ Pollution Range', value: 'pollution_depth' }
];

const renderChart = async () => {
  if (!myChart) return;
  myChart.showLoading();

  if (!cachedData || cachedData.city !== props.city) {
    cachedData = await getCityDetailData(props.city, 'PM2.5');
  }
  const data = cachedData;
  
  if (!data || !data.years) {
    myChart.hideLoading();
    myChart.setOption({ title: { text: 'No Data' } });
    return;
  }

  myChart.hideLoading();

  let option = {
    title: { left: 'center', textStyle: { fontSize: 16 } },
    tooltip: { trigger: 'axis', axisPointer: { type: 'cross' } },
    legend: { bottom: 0 },
    grid: { left: '10%', right: '12%', bottom: '15%', containLabel: true },
    xAxis: { type: 'category', data: data.years },
    yAxis: [],
    series: []
  };

  // === Mode 1: Summary ===
  if (currentMode.value === 'summary') {
    option.title.text = `${props.city}: Growth vs Environment`;
    option.grid.right = '15%'; // Leave space for 3rd axis
    
    option.yAxis = [
      { type: 'value', name: 'GDP ($)', position: 'left', axisLine: {show:true}, axisLabel: {formatter: v=>`$${v/1e9}B`} },
      { type: 'value', name: 'Pollution (ug/m3)', position: 'right', axisLine: {show:true, lineStyle: {color: '#EE6666'}} },
      { type: 'value', name: 'Pop.', position: 'right', offset: 60, axisLine: {show:true, lineStyle: {color: '#FAC858'}}, axisLabel: {formatter: v=>`${v/1e6}M`} }
    ];
    
    option.series = [
      { name: 'Total GDP', type: 'bar', yAxisIndex: 0, data: data.gdp_total, itemStyle: { color: '#5470C6', opacity: 0.3 } },
      { name: 'Pollution', type: 'line', yAxisIndex: 1, data: data.pollution, itemStyle: { color: '#EE6666' }, smooth: true },
      { name: 'Population', type: 'line', yAxisIndex: 2, data: data.population, itemStyle: { color: '#FAC858' }, lineStyle: { type: 'dashed' } }
    ];
  }

  // === Mode 2: EKC Analysis ===
  else if (currentMode.value === 'ekc') {
    option.title.text = `${props.city}: Environmental Kuznets Curve`;
    
    option.yAxis = [
      { type: 'value', name: 'GDP per Capita ($)', position: 'left' },
      { type: 'value', name: 'Concentration (ug/m3)', position: 'right', axisLine: {show:true, lineStyle: {color: '#EE6666'}} }
    ];

    option.series = [
      { name: 'GDP/Capita', type: 'line', smooth: true, yAxisIndex: 0, data: data.gdp_per_capita, areaStyle: { opacity: 0.1 }, itemStyle: { color: '#5470C6' } },
      { name: 'Pollution', type: 'line', smooth: true, yAxisIndex: 1, data: data.pollution, itemStyle: { color: '#EE6666' } }
    ];
  }

  // === Mode 3: Demographics ===
  else if (currentMode.value === 'demographics') {
    option.title.text = `${props.city}: Age Structure`;
    option.tooltip.trigger = 'axis';
    
    option.yAxis = [
      { type: 'value', name: 'Population', axisLabel: {formatter: v=>`${v/1000}k`} }
    ];

    const demo = data.demographics || {};
    option.series = [
      { name: '0-17', type: 'bar', stack: 'total', data: demo.age_0_17 || [], itemStyle: { color: '#91CC75' } },
      { name: '18-64 (Workforce)', type: 'bar', stack: 'total', data: demo.age_18_64 || [], itemStyle: { color: '#5470C6' } },
      { name: '65+ (Senior)', type: 'bar', stack: 'total', data: demo.age_65_plus || [], itemStyle: { color: '#FAC858' } }
    ];
  }

  // === Mode 4: Pollution Depth ===
  else if (currentMode.value === 'pollution_depth') {
    option.title.text = `${props.city}: Avg vs Max Pollution`;
    
    option.yAxis = [
      { type: 'value', name: 'Concentration (ug/m3)' }
    ];

    option.series = [
      { name: 'Average', type: 'line', data: data.pollution, itemStyle: { color: '#3BA272' }, lineStyle: { width: 3 }, smooth: true },
      { name: 'Max (Extreme)', type: 'line', data: data.pollution_max || [], itemStyle: { color: '#EE6666' }, lineStyle: { type: 'dashed' }, smooth: true, areaStyle: { opacity: 0.2, color: '#EE6666' } }
    ];
  }

  myChart.setOption(option, true);
};

onMounted(() => {
  myChart = echarts.init(chartDom.value);
  renderChart();
  window.addEventListener('resize', () => myChart.resize());
});

watch(() => props.city, () => { cachedData = null; renderChart(); });
watch(currentMode, () => { renderChart(); });
</script>

<template>
  <div class="chart-wrapper">
    <div class="chart-header">
      <div class="mode-tabs">
        <button v-for="mode in modes" :key="mode.value" :class="{ active: currentMode === mode.value }" @click="currentMode = mode.value">
          {{ mode.label }}
        </button>
      </div>
    </div>
    <div ref="chartDom" class="chart"></div>
  </div>
</template>

<style scoped>
.chart-wrapper { width: 100%; height: 100%; display: flex; flex-direction: column; }
.chart-header { display: flex; justify-content: center; padding: 10px 0; background-color: #fafafa; border-bottom: 1px solid #eee; }
.mode-tabs { display: flex; gap: 5px; background: #eee; padding: 3px; border-radius: 6px; }
.mode-tabs button { border: none; background: transparent; padding: 6px 12px; cursor: pointer; font-size: 12px; border-radius: 4px; color: #666; transition: all 0.2s; }
.mode-tabs button:hover { background: rgba(255,255,255,0.5); }
.mode-tabs button.active { background: #fff; color: #42b983; font-weight: bold; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
.chart { flex: 1; min-height: 300px; }
</style>