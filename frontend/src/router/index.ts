import { createRouter, createWebHistory } from 'vue-router'
import ProjectsView from '@/views/ProjectsView.vue'

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'projects', component: ProjectsView },
    {
      path: '/projects/:projectId',
      name: 'editor',
      component: () => import('@/views/EditorView.vue'),
      props: true,
    },
    { path: '/reglages', name: 'settings', component: () => import('@/views/SettingsView.vue') },
  ],
})
