<script setup>
import { ref, onMounted } from 'vue';
import * as echarts from 'echarts';
import { getMapData } from '@/utils/dataLoader';

const chartDom = ref(null);
const emit = defineEmits(['select']);

onMounted(async () => {
  const myChart = echarts.init(chartDom.value);
  myChart.showLoading();

  try {
    // 1. 加载地图 & 数据
    // 注意：确保你的 public/data/ 下有 USA.json
    const mapJsonRes = await fetch('/data/USA.json').then(res => res.json());
    echarts.registerMap('USA', mapJsonRes);

    const mapData = await getMapData();
    myChart.hideLoading();

    // 2. 定义 PM2.5 颜色分级标准 (参照 EPA 标准)
    // 0-12: Good (绿色)
    // 12-35: Moderate (黄色)
    // 35-55: Unhealthy for Sensitive (橙色)
    // 55+: Unhealthy (红色)
    
    const option = {
      // 标题
      title: {
        text: 'Real-time PM2.5 Monitoring',
        left: 'center',
        top: 10,
        textStyle: { color: '#333' }
      },
      tooltip: {
        trigger: 'item',
        formatter: (params) => {
          // params.value 格式: [经度, 纬度, 污染值]
          return `
            <div style="text-align:center; font-weight:bold">${params.name}</div>
            PM2.5: <span style="font-size:16px; color:${params.color}">${params.value[2]}</span> ug/m³
          `;
        }
      },
      // 🔥 核心升级：VisualMap (视觉映射组件)
      // 这就是自动变色的魔法！
      visualMap: {
        type: 'piecewise', // 分段式 (如果是 continuous 就是渐变条)
        left: 'left',
        bottom: '20',
        text: ['High', 'Low'],
        calculable: true,
        dimension: 2, // 指定用第3列数据(污染值)来决定颜色
        pieces: [
          { min: 55, label: '严重 (>55)', color: '#D94E5D' },      // 红色
          { min: 35, max: 55, label: '不健康 (35-55)', color: '#FF7F50' }, // 橙色
          { min: 12, max: 35, label: '一般 (12-35)', color: '#FFD700' },   // 黄色/金色
          { max: 12, label: '优良 (<12)', color: '#50a3ba' }       // 蓝绿色/绿色
        ],
        textStyle: { color: '#333' }
      },
      geo: {
        map: 'USA',
        roam: true, // 允许缩放
        zoom: 1.2,  // 默认放大一点
        label: { show: false },
        itemStyle: {
          areaColor: '#f5f5f5', // 地图背景色 (灰白)
          borderColor: '#ddd'
        },
        emphasis: {
          itemStyle: { areaColor: '#e6e6e6' }, // 鼠标悬停地图块颜色
          label: { show: false }
        }
      },
      series: [
        {
          name: 'PM2.5',
          type: 'effectScatter', // 带有呼吸效果的点，比普通 scatter 更醒目
          coordinateSystem: 'geo',
          data: mapData,
          // 🔥 优化交互：根据数值大小调整点的大小 (最小10px, 最大25px)
          symbolSize: function (val) {
            return Math.min(Math.max(val[2] * 0.8, 12), 30);
          },
          encode: { value: 2 },
          showEffectOn: 'render',
          rippleEffect: {
            brushType: 'stroke',
            scale: 3 // 涟漪大小
          },
          label: {
            show: false // 平时不显示名字，显得干净
          },
          emphasis: {
            // 鼠标悬停时，点变大，显示名字
            scale: true,
            label: {
              show: true,
              formatter: '{b}',
              position: 'right',
              fontWeight: 'bold',
              backgroundColor: 'rgba(255,255,255,0.8)',
              padding: [4, 8],
              borderRadius: 4
            }
          }
        }
      ]
    };

    myChart.setOption(option);

    // 点击事件
    myChart.on('click', (params) => {
      if (params.componentType === 'series') {
        // 高亮当前选中的点
        emit('select', params.name);
      }
    });

  } catch (error) {
    console.error("地图加载失败:", error);
    myChart.hideLoading();
  }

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
  min-height: 400px;
  border-radius: 8px; /* 给地图加个圆角 */
}
</style>