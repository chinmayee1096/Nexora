import axios from 'axios';
export const api=axios.create({baseURL:import.meta.env.VITE_API_URL||'http://localhost:8000/api'});
api.interceptors.request.use(c=>{const t=localStorage.getItem('nexora-token');if(t)c.headers.Authorization=`Bearer ${t}`;return c});
export const logged=()=>Boolean(localStorage.getItem('nexora-token'));
