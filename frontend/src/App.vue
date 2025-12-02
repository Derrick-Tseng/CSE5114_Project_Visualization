<script setup lang="js">
import { ref } from 'vue';
import USMap from './components/USMap.vue';
import TrendChart from './components/TrendChart.vue';
import DetailChart from './components/DetailChart.vue';

const selectedCity = ref('New York City'); 

const handleCitySelect = (city) => {
  console.log("User selected:", city);
  selectedCity.value = city;
};
</script>

<template>
  <div class="dashboard-container">
    <header class="header">
      <h1>US Air Quality & Economic Insights</h1>
    </header>

    <div class="top-row">
      <div class="card map-card">
        <h3>Regional Overview</h3>
        <USMap @select="handleCitySelect" />
      </div>
      
      <div class="card detail-card">
        <DetailChart :city="selectedCity" />
      </div>
    </div>

    <div class="bottom-row">
      <div class="card trend-card">
        <TrendChart /> 
      </div>
    </div>
  </div>
</template>

<style scoped>
.dashboard-container {
  padding: 20px;
  background-color: #f5f7fa;
  min-height: 100vh;
  font-family: 'Helvetica Neue', Arial, sans-serif;
}
.header h1 { text-align: center; color: #2c3e50; margin-bottom: 20px; }
.top-row { display: flex; gap: 20px; height: 500px; margin-bottom: 20px; }
.map-card { flex: 3; }
.detail-card { flex: 2; }
.bottom-row { height: 350px; }
.card {
  background: white;
  border-radius: 8px;
  padding: 15px;
  box-shadow: 0 2px 12px 0 rgba(0,0,0,0.1);
  display: flex;
  flex-direction: column;
}
h3 { margin: 0 0 10px 0; color: #333; border-left: 4px solid #42b983; padding-left: 10px; }
</style>