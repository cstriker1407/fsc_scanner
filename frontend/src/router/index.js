import { createRouter, createWebHistory } from 'vue-router'
import ProjectList from '../views/ProjectList.vue'
import ProjectDetail from '../views/ProjectDetail.vue'
import VersionDetail from '../views/VersionDetail.vue'
import ToolPresetManager from '../views/ToolPresetManager.vue'
import About from '../views/About.vue'

const routes = [
  { path: '/', redirect: '/projects' },
  { path: '/projects', component: ProjectList },
  { path: '/projects/:id', component: ProjectDetail },
  { path: '/versions/:id', component: VersionDetail },
  { path: '/config/presets', component: ToolPresetManager },
  { path: '/about', component: About },
  // Legacy redirect
  { path: '/config/rulesets', redirect: '/config/presets' },
]

export default createRouter({
  history: createWebHistory(),
  routes,
})
