import { createApp } from 'vue';
import App from './App.vue';
import router from './router';
import ElementPlus from 'element-plus';
import 'element-plus/dist/index.css';
import * as ElementPlusIconsVue from '@element-plus/icons-vue';
import { createPinia } from 'pinia';
import Toast from 'vue-toastification';
import 'vue-toastification/dist/index.css';
import { library } from '@fortawesome/fontawesome-svg-core';
import { FontAwesomeIcon } from '@fortawesome/vue-fontawesome';
import { 
  faHome, faChartLine, faUser, faSignInAlt, faUserPlus, 
  faFilm, faComments, faStar, faStarHalfAlt, faSignOutAlt,
  faCog, faTrash, faEdit, faCheck, faTimes, faSearch,
  faSpinner, faEnvelope, faPhone, faMapMarkerAlt
} from '@fortawesome/free-solid-svg-icons';
import { faGithub, faTwitter } from '@fortawesome/free-brands-svg-icons';

// 添加图标到库
library.add(
  faHome, faChartLine, faUser, faSignInAlt, faUserPlus, 
  faFilm, faComments, faStar, faStarHalfAlt, faSignOutAlt,
  faCog, faTrash, faEdit, faCheck, faTimes, faSearch,
  faSpinner, faEnvelope, faPhone, faMapMarkerAlt,
  faGithub, faTwitter
);

// 创建Vue应用实例
const app = createApp(App);

// 注册所有Element Plus图标
for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component);
}

// 注册FontAwesome组件
app.component('font-awesome-icon', FontAwesomeIcon);

// 创建并使用Pinia状态管理
const pinia = createPinia();
app.use(pinia);

// 配置Toast通知
const toastOptions = {
  position: "top-right",
  timeout: 3000,
  closeOnClick: true,
  pauseOnFocusLoss: true,
  pauseOnHover: true,
  draggable: true,
  draggablePercent: 0.6,
  showCloseButtonOnHover: false,
  hideProgressBar: false,
  closeButton: "button",
  icon: true,
  rtl: false,
  transition: "Vue-Toastification__bounce",
  maxToasts: 20,
  newestOnTop: true
};

// 全局错误处理
app.config.errorHandler = (err, vm, info) => {
  console.error('Vue错误:', err);
  
  // 向后端报告错误
  fetch('/logs', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      error: err ? err.toString() : '未知Vue错误',
      stack: err ? err.stack : '',
      info: info,
      url: window.location.href
    })
  }).catch(error => {
    console.error('错误上报失败:', error);
  });
};

// 使用插件
app.use(router);
app.use(ElementPlus);
app.use(Toast, toastOptions);

// 挂载应用
app.mount('#app');

// 设置页面标题
document.title = '电影情感分析系统';

// 全局未捕获Promise错误处理
window.addEventListener('unhandledrejection', event => {
  console.error('未处理的Promise拒绝:', event.reason);
  
  // 向后端报告错误
  fetch('/logs', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      error: '未处理的Promise拒绝',
      reason: event.reason ? event.reason.toString() : '未知原因',
      stack: event.reason && event.reason.stack ? event.reason.stack : '',
      url: window.location.href
    })
  }).catch(error => {
    console.error('错误上报失败:', error);
  });
});

// 控制台欢迎信息
console.log('%c 电影情感分析系统 %c 基于BERT的中文电影评论情感分析与可视化系统 ',
  'background:#ffc107; color:#303133; padding: 5px; border-radius: 3px 0 0 3px;',
  'background:#303133; color:#fff; padding: 5px; border-radius: 0 3px 3px 0;'
);