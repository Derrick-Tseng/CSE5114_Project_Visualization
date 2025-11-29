<script setup>
import { ref, onMounted, watch } from 'vue';
import * as echarts from 'echarts';
import { getCityDetailData } from '@/utils/dataLoader';

// 接收父组件传来的 props
const props = defineProps({
  city: {
    type: String,
    required: true
  }
});

const chartDom = ref(null);
let myChart = null;

// 核心画图函数
const renderChart = async (cityName) => {
  if (!myChart) return;
  myChart.showLoading();

  try {
    // 1. 调用我们在 dataLoader 里写好的神奇函数
    const data = await getCityDetailData(cityName, 'PM2.5'); 
    
    // 2. 如果没数据（比如 CSV 读失败了），给个提示
    if (!data.years || data.years.length === 0) {
      console.warn(`No data found for ${cityName}`);
      myChart.hideLoading();
      return;
    }

    myChart.hideLoading();

    // 3. 配置双轴图
    const option = {
      title: {
        text: `${cityName}: Economic vs Environmental`,
        left: 'center'
      },
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'cross' }
      },
      legend: {
        data: ['GDP per Capita', 'PM2.5 Pollution'],
        bottom: 0
      },
      grid: {
        left: '10%', right: '10%', bottom: '15%'
      },
      xAxis: {
        type: 'category',
        data: data.years,
        axisPointer: { type: 'shadow' }
      },
      yAxis: [
        {
          type: 'value',
          name: 'GDP ($)',
          position: 'left',
          axisLine: { show: true, lineStyle: { color: '#5470C6' } },
          axisLabel: { formatter: '${value}' }
        },
        {
          type: 'value',
          name: 'PM2.5 (ug/m3)',
          position: 'right',
          axisLine: { show: true, lineStyle: { color: '#EE6666' } },
          axisLabel: { formatter: '{value}' }
        }
      ],
      series: [
        {
          name: 'GDP per Capita',
          type: 'line', // 或者 'bar' 看你喜好
          yAxisIndex: 0, // 对应左轴
          data: data.gdp,
          itemStyle: { color: '#5470C6' }
        },
        {
          name: 'PM2.5 Pollution',
          type: 'line',
          smooth: true,
          yAxisIndex: 1, // 对应右轴
          data: data.pollution,
          itemStyle: { color: '#EE6666' }
        }
      ]
    };

    myChart.setOption(option);

  } catch (error) {
    console.error("图表渲染失败:", error);
    myChart.hideLoading();
  }
};

onMounted(() => {
  myChart = echarts.init(chartDom.value);
  // 初始化时画一次
  renderChart(props.city);
  window.addEventListener('resize', () => myChart.resize());
});

// 监听: 当地图上选的城市变了，这里自动重画
watch(() => props.city, (newCity) => {
  renderChart(newCity);
});
</script>

<template>
  <div ref="chartDom" class="chart-container"></div>
</template>

<style scoped>
.chart-container {
  width: 100%;
  height: 100%;
  min-height: 300px;
}
</style>