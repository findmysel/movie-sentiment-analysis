/**
 * performance.js - 前端性能优化工具函数集合
 * 提供页面性能监控、资源加载优化、组件渲染优化等功能
 */

import { ref, onMounted, onUnmounted } from 'vue';
import debounce from 'lodash.debounce';

/**
 * 页面性能指标收集
 * 收集关键性能指标并可选择性地上报到服务器
 * @param {Object} options 配置选项
 * @param {Boolean} options.autoReport 是否自动上报数据
 * @param {String} options.endpoint 上报的API端点
 * @returns {Object} 性能指标和相关方法
 */
export function usePerformanceMonitor(options = {}) {
  const defaultOptions = {
    autoReport: false,
    endpoint: '/logs/performance',
    sampleRate: 0.1, // 采样率10%
  };
  
  const config = { ...defaultOptions, ...options };
  const metrics = ref({
    fcp: 0, // First Contentful Paint
    lcp: 0, // Largest Contentful Paint
    fid: 0, // First Input Delay
    cls: 0, // Cumulative Layout Shift
    ttfb: 0, // Time to First Byte
    loadTime: 0, // 页面加载总时间
  });
  
  const isCollecting = ref(false);
  
  // 收集性能指标
  const collectMetrics = () => {
    try {
      isCollecting.value = true;
      
      // 如果浏览器支持Performance API
      if (window.performance && window.performance.timing) {
        const timing = window.performance.timing;
        
        // 计算基本指标
        metrics.value.ttfb = timing.responseStart - timing.navigationStart;
        metrics.value.loadTime = timing.loadEventEnd - timing.navigationStart;
        
        // 使用Performance Observer API收集更多指标
        if ('PerformanceObserver' in window) {
          // FCP
          const fcpObserver = new PerformanceObserver((entryList) => {
            const entries = entryList.getEntries();
            if (entries.length > 0) {
              metrics.value.fcp = entries[0].startTime;
              fcpObserver.disconnect();
            }
          });
          
          // LCP
          const lcpObserver = new PerformanceObserver((entryList) => {
            const entries = entryList.getEntries();
            if (entries.length > 0) {
              metrics.value.lcp = entries[entries.length - 1].startTime;
            }
          });
          
          // FID
          const fidObserver = new PerformanceObserver((entryList) => {
            const entries = entryList.getEntries();
            if (entries.length > 0) {
              metrics.value.fid = entries[0].processingStart - entries[0].startTime;
              fidObserver.disconnect();
            }
          });
          
          // CLS
          const clsObserver = new PerformanceObserver((entryList) => {
            let clsValue = 0;
            for (const entry of entryList.getEntries()) {
              if (!entry.hadRecentInput) {
                clsValue += entry.value;
              }
            }
            metrics.value.cls = clsValue;
          });
          
          // 开始观察
          try {
            fcpObserver.observe({ type: 'paint', buffered: true });
            lcpObserver.observe({ type: 'largest-contentful-paint', buffered: true });
            fidObserver.observe({ type: 'first-input', buffered: true });
            clsObserver.observe({ type: 'layout-shift', buffered: true });
          } catch (e) {
            console.warn('性能观察API不可用:', e);
          }
        }
      }
    } catch (error) {
      console.error('收集性能指标失败:', error);
    }
  };
  
  // 上报性能数据
  const reportMetrics = async () => {
    try {
      // 采样控制
      if (Math.random() > config.sampleRate) {
        return;
      }
      
      // 添加用户和环境信息
      const reportData = {
        ...metrics.value,
        url: window.location.href,
        userAgent: navigator.userAgent,
        timestamp: new Date().toISOString(),
        screenSize: `${window.innerWidth}x${window.innerHeight}`,
        connection: navigator.connection ? 
          {
            effectiveType: navigator.connection.effectiveType,
            downlink: navigator.connection.downlink,
            rtt: navigator.connection.rtt
          } : null
      };
      
      // 发送数据
      await fetch(config.endpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(reportData),
        // 使用keepalive确保页面卸载时数据也能发送
        keepalive: true
      });
    } catch (error) {
      console.error('上报性能指标失败:', error);
    }
  };
  
  onMounted(() => {
    // 页面加载完成后收集指标
    window.addEventListener('load', () => {
      // 延迟收集以确保所有指标都已可用
      setTimeout(() => {
        collectMetrics();
        
        if (config.autoReport) {
          reportMetrics();
        }
      }, 1000);
    });
  });
  
  return {
    metrics,
    isCollecting,
    collectMetrics,
    reportMetrics
  };
}

/**
 * 图片懒加载指令
 * @param {Vue} app Vue应用实例
 */
export function registerLazyLoadDirective(app) {
  app.directive('lazy-load', {
    mounted(el, binding) {
      function loadImage() {
        const imageElement = el.tagName === 'IMG' ? el : el.querySelector('img');
        if (imageElement) {
          imageElement.addEventListener('load', () => {
            setTimeout(() => {
              el.classList.add('loaded');
            }, 100);
          });
          imageElement.addEventListener('error', () => {
            console.warn('图片加载失败:', binding.value);
            // 可以设置一个默认的错误图片
            imageElement.src = 'https://picsum.photos/200/300?grayscale';
          });
          imageElement.src = binding.value;
        }
      }

      function handleIntersect(entries, observer) {
        entries.forEach(entry => {
          if (entry.isIntersecting) {
            loadImage();
            observer.unobserve(el);
          }
        });
      }

      // 使用IntersectionObserver进行懒加载
      if ('IntersectionObserver' in window) {
        const observer = new IntersectionObserver(handleIntersect, {
          rootMargin: '50px 0px',
          threshold: 0.01
        });
        observer.observe(el);
      } else {
        // 降级处理
        loadImage();
      }
    }
  });
}

/**
 * 组件渲染优化Hook
 * 使用防抖和节流优化频繁更新的组件
 * @param {Function} renderFn 渲染函数
 * @param {Object} options 配置选项
 * @returns {Object} 优化后的渲染函数和状态
 */
export function useOptimizedRender(renderFn, options = {}) {
  const defaultOptions = {
    debounceWait: 300,
    throttleWait: 200,
    immediate: false
  };
  
  const config = { ...defaultOptions, ...options };
  const isRendering = ref(false);
  
  // 防抖处理
  const debouncedRender = debounce(async (...args) => {
    try {
      isRendering.value = true;
      await renderFn(...args);
    } catch (error) {
      console.error('渲染错误:', error);
    } finally {
      isRendering.value = false;
    }
  }, config.debounceWait, { leading: config.immediate });
  
  // 取消防抖
  onUnmounted(() => {
    debouncedRender.cancel();
  });
  
  return {
    render: debouncedRender,
    isRendering
  };
}

/**
 * 资源预加载
 * @param {Array} resources 需要预加载的资源URL数组
 * @param {String} type 资源类型 ('image'|'script'|'style')
 */
export function preloadResources(resources = [], type = 'image') {
  if (!Array.isArray(resources) || resources.length === 0) {
    return;
  }
  
  // 延迟执行，不阻塞主线程
  setTimeout(() => {
    try {
      resources.forEach(url => {
        if (type === 'image') {
          const img = new Image();
          img.src = url;
        } else if (type === 'script') {
          const link = document.createElement('link');
          link.rel = 'preload';
          link.as = 'script';
          link.href = url;
          document.head.appendChild(link);
        } else if (type === 'style') {
          const link = document.createElement('link');
          link.rel = 'preload';
          link.as = 'style';
          link.href = url;
          document.head.appendChild(link);
        }
      });
    } catch (error) {
      console.warn('资源预加载失败:', error);
    }
  }, 300);
}

/**
 * 内存使用监控
 * 仅在支持的浏览器中工作
 * @returns {Object} 内存使用情况和监控方法
 */
export function useMemoryMonitor() {
  const memoryInfo = ref(null);
  let intervalId = null;
  
  const startMonitoring = (interval = 10000) => {
    if (!window.performance || !window.performance.memory) {
      console.warn('当前浏览器不支持内存监控API');
      return;
    }
    
    // 立即获取一次
    updateMemoryInfo();
    
    // 定期获取
    intervalId = setInterval(updateMemoryInfo, interval);
  };
  
  const stopMonitoring = () => {
    if (intervalId) {
      clearInterval(intervalId);
      intervalId = null;
    }
  };
  
  const updateMemoryInfo = () => {
    if (window.performance && window.performance.memory) {
      const memory = window.performance.memory;
      memoryInfo.value = {
        totalJSHeapSize: formatBytes(memory.totalJSHeapSize),
        usedJSHeapSize: formatBytes(memory.usedJSHeapSize),
        jsHeapSizeLimit: formatBytes(memory.jsHeapSizeLimit),
        usagePercentage: Math.round((memory.usedJSHeapSize / memory.jsHeapSizeLimit) * 100)
      };
    }
  };
  
  const formatBytes = (bytes) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };
  
  onUnmounted(() => {
    stopMonitoring();
  });
  
  return {
    memoryInfo,
    startMonitoring,
    stopMonitoring,
    updateMemoryInfo
  };
}

/**
 * 检测浏览器是否支持特定功能
 * @returns {Object} 浏览器功能支持情况
 */
export function detectBrowserFeatures() {
  return {
    webp: testWebP(),
    webgl: testWebGL(),
    touchscreen: 'ontouchstart' in window,
    serviceWorker: 'serviceWorker' in navigator,
    webShare: 'share' in navigator,
    notification: 'Notification' in window,
    geolocation: 'geolocation' in navigator,
    webRTC: 'RTCPeerConnection' in window,
    webAudio: 'AudioContext' in window || 'webkitAudioContext' in window,
    webSpeech: 'SpeechRecognition' in window || 'webkitSpeechRecognition' in window,
    webVR: 'getVRDisplays' in navigator,
    webXR: 'xr' in navigator
  };
}

// 检测WebP支持
function testWebP() {
  try {
    const canvas = document.createElement('canvas');
    if (canvas.getContext && canvas.getContext('2d')) {
      return canvas.toDataURL('image/webp').indexOf('data:image/webp') === 0;
    }
  } catch (e) {}
  return false;
}

// 检测WebGL支持
function testWebGL() {
  try {
    const canvas = document.createElement('canvas');
    return !!(window.WebGLRenderingContext && 
      (canvas.getContext('webgl') || canvas.getContext('experimental-webgl')));
  } catch (e) {
    return false;
  }
}

/**
 * 组件渲染性能追踪
 * @param {String} componentName 组件名称
 * @returns {Object} 开始和结束追踪的方法
 */
export function useRenderTracker(componentName) {
  let startTime = 0;
  
  const startTracking = () => {
    startTime = performance.now();
    console.log(`[性能] ${componentName} 开始渲染`);
  };
  
  const endTracking = () => {
    if (startTime === 0) return;
    
    const endTime = performance.now();
    const duration = endTime - startTime;
    console.log(`[性能] ${componentName} 渲染完成，耗时: ${duration.toFixed(2)}ms`);
    
    // 如果渲染时间过长，发出警告
    if (duration > 100) {
      console.warn(`[性能警告] ${componentName} 渲染时间过长: ${duration.toFixed(2)}ms`);
    }
    
    startTime = 0;
  };
  
  return {
    startTracking,
    endTracking
  };
}