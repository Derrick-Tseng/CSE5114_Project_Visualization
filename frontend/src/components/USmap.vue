<script setup>
import { ref, onMounted } from 'vue';
import * as echarts from 'echarts';
import axios from 'axios';
import { getMapData } from '@/utils/dataLoader'; // 假设你在这个文件里写了个获取地图点位数据的函数

const chartDom = ref(null);
const emit = defineEmits(['select']); // 定义发送给父组件的事件

onMounted(async () => {
  const myChart = echarts.init(chartDom.value);
  myChart.showLoading();

  try {
    // 1. 加载美国地图轮廓 (GeoJSON)
    const mapJsonRes = await axios.get('/data/USA.json');
    echarts.registerMap('USA', mapJsonRes.data);

    // 2. 获取城市点位数据 (目前先用假数据测试，或者你已经在 dataLoader 写好了逻辑)
    // 这是一个临时的 Mock 数据，确保地图能先跑起来
    // const mapData = [
    //   { name: "New York", value: [-74.0060, 40.7128, 12] }, // [经度, 纬度, 污染值]
    //   { name: "Los Angeles", value: [-118.2437, 34.0522, 25] },
    //   { name: "Chicago", value: [-87.6298, 41.8781, 18] },
    //   { name: "Atlanta", value: [-84.39576, 33.77933, 23] },
    //   { name: "St. Louis", value: [-90.1994, 38.6270, 15] }
    // ];
    const mapData = await getMapData();

    myChart.hideLoading();

    // 3. 配置 ECharts
    const option = {
      tooltip: {
        trigger: 'item',
        formatter: (params) => {
          return `${params.name}<br/>PM2.5: ${params.value[2]}`;
        }
      },
      geo: {
        map: 'USA',
        roam: true, // 允许缩放平移
        itemStyle: {
          areaColor: '#eee',
          borderColor: '#ccc'
        },
        emphasis: {
          itemStyle: { areaColor: '#ddd' }
        }
      },
      series: [
        {
          name: 'Cities',
          type: 'effectScatter', // 带有涟漪效果的点
          coordinateSystem: 'geo',
          data: mapData,
          symbolSize: 15,
          itemStyle: {
            color: '#d94e5d'
          },
          encode: {
            value: 2 // 告诉 ECharts，data 里的第3个数(下标2)是污染值
          }
        }
      ]
    };

    myChart.setOption(option);

    // 4. 点击事件：点城市，通知 App.vue
    myChart.on('click', (params) => {
      if (params.componentType === 'series') {
        emit('select', params.name);
      }
    });

  } catch (error) {
    console.error("地图加载失败:", error);
    myChart.hideLoading();
  }

  // 自适应窗口大小
  window.addEventListener('resize', () => myChart.resize());
});
</script>

<template>
  <div ref="chartDom" class="chart-container"></div>
</template>

<style scoped>
.chart-container {
  width: 100%;
  height: 100%;
  min-height: 400px; /* 确保有高度 */
}
</style>