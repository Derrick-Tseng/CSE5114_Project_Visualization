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

// 1. 获取地图数据 (适配 Object 格式)
export const getMapData = async () => {
  try {
    const res = await axios.get(`${API_BASE_URL}/api/map`);
    
   
    // 后端返回: { "data": { "Atlanta": { "lat":... }, "Boston": { ... } } }
    const rawData = res.data.data || res.data; 
    
    // 将 Object 转换为 ECharts 需要的 Array
    // 目标格式: [{ name: 'Atlanta', value: [lon, lat, value] }, ...]
    const mapPoints = Object.keys(rawData).map(cityName => {
      const cityInfo = rawData[cityName];
      return {
        name: cityName,
        value: [
          cityInfo.lon,   // 经度
          cityInfo.lat,   // 纬度
          cityInfo.value  // 污染数值
        ]
      };
    });

    return mapPoints;
  } catch (err) {
    console.error("Map API Error", err);
    return [];
  }
};

// 2. 获取趋势数据 (适配 Derrick 的 Object 格式)
export const getUnifiedTrendData = async (rawType) => {
  try {
    const typeMapping = {
      'PM2.5': 'pollutant_pm25',
      'NO2':   'pollutant_no2',
      'Ozone': 'pollutant_ozone',
      'GDP':   'gdp'
    };
    // 容错处理：转小写匹配，防止大小写问题
    const backendType = typeMapping[rawType] || rawType.toLowerCase();

    console.log(`[Trend] 正在请求类型: ${backendType}`);
    const res = await axios.get(`${API_BASE_URL}/api/trend`, {
      params: { type: backendType }
    });

    const data = res.data;
    console.log("[Trend] 后端返回原始数据:", data);

    // === 开始解析 ===
    const citiesSeries = [];
    let years = [];

    // 遍历对象的所有 Key
    for (const [key, val] of Object.entries(data)) {
      // 1. 跳过非城市字段 (比如 "type", "meta" 等)
      if (key === 'type' || key === 'meta' || typeof val !== 'object') {
        continue;
      }

      // 2. 检查是不是有效的城市数据对象 (必须包含 values 数组)
      if (val && Array.isArray(val.values)) {
        // 这是一个城市！
        citiesSeries.push({
          name: key,        // 城市名 (例如 "Atlanta")
          data: val.values  // 数据数组
        });

        // 3. 顺便生成年份轴 (只生成一次)
        if (years.length === 0) {
          const start = Number(val.start_year) || 2001;
          const end = Number(val.end_year) || 2023;
          // 生成年份数组 [2001, 2002, ... 2023]
          for (let y = start; y <= end; y++) {
            years.push(y);
          }
        }
      }
    }

    console.log(`[Trend] 解析完成: 找到 ${citiesSeries.length} 个城市, 年份 ${years.length} 个`);

    return {
      years: years || [],
      cities: citiesSeries || []
    };

  } catch (err) {
    console.error("[Trend] 请求或解析失败:", err);
    return { years: [], cities: [] };
  }
};

// ... (后面的 getCityDetailData 不变) ...

// 3. 获取详情数据 (修正参数值)
export const getCityDetailData = async (cityName, pollutant = 'PM2.5') => {
  try {
    const fipsCode = cityFipsMap[cityName];
    if (!fipsCode) return null;

    // 1. 发送请求
    const res = await axios.get(`${API_BASE_URL}/api/detail`, {
      params: { fips: fipsCode } 
    });
    
    const raw = res.data;
    console.log("Detail API 完整数据:", raw); 

    // 2. 解析年份 (以 GDP 数据为准)
    // 注意：数据里 start_year 是数字 2001
    const startYear = raw.gdp?.start_year || 2001;
    const endYear = raw.gdp?.end_year || 2023;
    const years = [];
    for (let y = startYear; y <= endYear; y++) years.push(y);

    // 3. 解析 GDP
    const gdpTotal = raw.gdp?.values || [];

    // 4. 解析人口 (总量 & 结构)
    // 安全获取函数：防止某个字段没有
    const getPop = (key) => raw.population?.[key]?.values || [];
    
    const popTotal = getPop('TOTAL_POPULATION');
    const popMale = getPop('TOTAL_MALE_POPULATION');
    const popFemale = getPop('TOTAL_FEMALE_POPULATION');
    
    // 年龄结构 (为了堆叠图，我们保证长度对齐)
    const age0_4 = getPop('POPULATION_0_4');
    const age5_17 = getPop('POPULATION_5_17');
    const age18_64 = getPop('POPULATION_18_64');
    const age65_plus = getPop('POPULATION_65_PLUS');

    // 5. 解析污染数据 (根据 pollutant 参数动态取值)
    // pollutant 参数可能是 "PM2.5", "NO2"
    // 后端 Key 格式: "AVG_PM25_MEAN", "MAX_PM25_MAX"
    const pKey = pollutant.replace('.', '').toUpperCase(); // PM2.5 -> PM25
    
    const pollutionAvg = raw.pollution?.[`AVG_${pKey}_MEAN`]?.values || [];
    const pollutionMax = raw.pollution?.[`MAX_${pKey}_MAX`]?.values || [];

    // 6. 计算人均 GDP
    const gdpPerCapita = gdpTotal.map((val, i) => {
        const pop = popTotal[i] || 1; // 防止除以0
        return val / pop;
    });

    const round2 = (num) => (typeof num === 'number' ? Math.round(num * 100) / 100 : num);

    // 7. 返回全套大礼包
    return {
      city: cityName,
      years: years,

      // 核心数据 (加上 .map(round2) 处理小数)
      gdp_per_capita: gdpPerCapita.map(round2),
      pollution: pollutionAvg.map(round2),      // 👈 用你自己的变量名
      pollution_max: pollutionMax.map(round2),

      // 总量数据 (人口通常取整，不用 round2，或者也可以加)
      gdp_total: gdpTotal,
      population: popTotal,

      // 人口结构
      demographics: {
        // 💡 把 0-4 和 5-17 岁加起来，变成 0-17 岁给图表用
        age_0_17: (age0_4 || []).map((v, i) => round2(v + (age5_17[i] || 0))),
        age_18_64: age18_64.map(round2),
        age_65_plus: age65_plus.map(round2),
        
        // 性别 (保留着备用)
        male: popMale,   // 👈 修正了你的拼写错误 malo
        female: popFemale
      }
    };

  } catch (err) {
    console.error("Detail API Error:", err);
    return null;
  }
};