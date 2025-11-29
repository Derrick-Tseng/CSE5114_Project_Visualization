import axios from 'axios';
import { cityFipsMap } from './cityFipsMap';

const API_BASE_URL = 'http://localhost:8000'; 

// === 1. 翻译字典 (前端显示名 -> 后端内部名) ===
const typeMapping = {
  'PM2.5': 'pollutant_pm25',
  'NO2':   'pollutant_no2',
  'Ozone': 'pollutant_ozone',
  'GDP':   'gdp',
  'Population': 'population'
};

// 1. 获取地图数据
export const getMapData = async () => {
  try {
    const res = await axios.get(`${API_BASE_URL}/api/map`);
    return res.data;
  } catch (err) {
    console.error("Map API Error", err);
    return [];
  }
};

// 2. 获取趋势数据 (已修正 URL 和 参数值)
export const getUnifiedTrendData = async (rawType) => {
  try {
    // 翻译参数: PM2.5 -> pollutant_pm25
    // 注意: 这里先把 rawType 转小写再匹配，防止大小写不一致
    const backendType = typeMapping[rawType] || rawType.toLowerCase(); 

    // URL 改成单数 trend，参数名改成 type
    const res = await axios.get(`${API_BASE_URL}/api/trend`, {
      params: { type: backendType } 
    });
    return res.data;
  } catch (err) {
    console.error("Trend API Error", err);
    return { years: [], cities: [] };
  }
};

// 3. 获取详情数据 (修正参数值)
export const getCityDetailData = async (cityName, pollutant = 'PM2.5') => {
  try {
    const fipsCode = cityFipsMap[cityName];
    if (!fipsCode) return null;

    // 详情接口可能不需要 pollutant 参数 (因为后端一次性返回所有数据)
    // 但如果后端报错说缺参数，你也得把 PM2.5 翻译一下传过去
    // 这里我们先只传 fips 试试，因为根据 Python 代码看它只依赖 fips
    const res = await axios.get(`${API_BASE_URL}/api/detail`, {
      params: { fips: fipsCode } 
    });
    return res.data;
  } catch (err) {
    console.error("Detail API Error", err);
    return null;
  }
};