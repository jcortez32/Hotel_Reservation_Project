import { createRouter, createWebHistory } from 'vue-router'
import Book from './pages/Book.vue'
import Home from './pages/Home.vue'
import login from './pages/login.vue'
import Register from './pages/Register.vue'
import Profile from './pages/Profile.vue'
import Reservations from './pages/Reservations.vue'
import Room from './pages/Room.vue'

 
const routes = [
  {
    path:'/book',
    name: 'book',
    component: Book
  },
  {
    path: '/',
    name: 'home',
    component: Home,
  },
  {
    path: '/login',
    name: 'login',
    component: login,
  },
  {
    path: '/register',
    name: 'register',
    component: Register,
  },
  {
    path: '/profile',
    name: 'profile',
    component: Profile,
  },
  {
    path: '/reservation',
    name: 'reservation',
    component: Reservations,
  },
  {
    path: '/room',
    name: 'room',
    component: Room,
  },
]
 
const router = createRouter({
  history: createWebHistory(),
  routes,
})
 
export default router