import { createRouter, createWebHashHistory } from 'vue-router';

const routes = [
  {
    path: '/',
    name: 'Home',
    component: () => import('../views/Home.vue'),
    meta: {
      title: '首页 - 电影情感分析系统'
    }
  },
  {
    path: '/movie/:id',
    name: 'MovieDetail',
    component: () => import('../views/MovieDetail.vue'),
    meta: {
      title: '电影详情 - 电影情感分析系统'
    }
  },
  {
    path: '/trend',
    name: 'SentimentTrend',
    component: () => import('../views/SentimentTrend.vue'),
    meta: {
      title: '情感趋势 - 电影情感分析系统'
    }
  },
  {
    path: '/sentiment-trend',
    redirect: '/trend',
    meta: {
      title: '情感趋势 - 电影情感分析系统'
    }
  },
  {
    path: '/admin',
    name: 'Admin',
    component: () => import('../views/Admin.vue'),
    meta: {
      title: '管理后台 - 电影情感分析系统',
      requiresAuth: true,
      requiresAdmin: true
    }
  },
  {
    path: '/profile',
    name: 'Profile',
    component: () => import('../views/Profile.vue'),
    meta: {
      title: '个人中心 - 电影情感分析系统',
      requiresAuth: true
    }
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('../views/Login.vue'),
    meta: {
      title: '登录 - 电影情感分析系统',
      allowAnonymous: true
    }
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('../views/Register.vue'),
    meta: {
      title: '注册 - 电影情感分析系统',
      allowAnonymous: true
    }
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'NotFound',
    component: () => import('../views/NotFound.vue'),
    meta: {
      title: '页面未找到 - 电影情感分析系统',
      allowAnonymous: true
    }
  }
];

const router = createRouter({
  history: createWebHashHistory(),
  routes
});

// 防循环重定向标记
let isRedirecting = false;

// 全局前置守卫
router.beforeEach((to, from, next) => {
  // 设置页面标题
  document.title = to.meta.title || '电影情感分析系统';
  
  // 获取用户信息
  const userStr = localStorage.getItem('user');
  const token = localStorage.getItem('token');
  const isLoggedIn = userStr && token;
  let isAdmin = false;
  
  if (isLoggedIn) {
    try {
      const user = JSON.parse(userStr);
      isAdmin = user.role === 'admin';
    } catch (e) {
      console.error('解析用户信息失败', e);
      // 清除无效的用户信息
      localStorage.removeItem('user');
      localStorage.removeItem('token');
    }
  }
  
  // 处理需要登录的路由
  if (to.meta.requiresAuth && !isLoggedIn) {
    if (isRedirecting) {
      next(false);
      return;
    }
    isRedirecting = true;
    next({
      path: '/login',
      query: { redirect: to.fullPath }
    });
    setTimeout(() => { isRedirecting = false; }, 100);
    return;
  }
  
  // 处理需要管理员权限的路由
  if (to.meta.requiresAdmin && !isAdmin) {
    if (isRedirecting) {
      next(false);
      return;
    }
    isRedirecting = true;
    next({ path: '/' });
    setTimeout(() => { isRedirecting = false; }, 100);
    return;
  }
  
  // 已登录用户访问登录/注册页面时重定向到首页
  if (isLoggedIn && (to.name === 'Login' || to.name === 'Register')) {
    // 防止循环重定向
    if (from.name === 'Home' || isRedirecting) {
      next(false);
    } else {
      isRedirecting = true;
      next({ path: '/' });
      setTimeout(() => { isRedirecting = false; }, 100);
    }
    return;
  }
  
  // 重置重定向标记
  isRedirecting = false;
  next();
});

// 全局后置守卫
router.afterEach((to, from) => {
  // 重置重定向标记
  setTimeout(() => { isRedirecting = false; }, 100);
});

// 全局错误处理
const handleRouterError = (error) => {
  console.error('路由错误:', error);
  
  // 尝试恢复到首页
  if (router.currentRoute.value.path !== '/') {
    router.push('/').catch(err => {
      console.error('路由恢复失败:', err);
    });
  }
  
  // 可以在这里添加错误上报逻辑
  if (window.fetch) {
    fetch('/logs', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        error: error.toString(),
        stack: error.stack || '',
        url: window.location.href,
        type: 'router_error'
      })
    }).catch(err => {
      console.error('路由错误上报失败:', err);
    });
  }
};

router.onError(handleRouterError);

// 路由导航失败处理
router.isReady().catch(error => {
  console.error('路由初始化失败:', error);
  handleRouterError(error);
});

export default router;