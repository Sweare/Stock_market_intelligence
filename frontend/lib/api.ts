/**
 * API client for Congressional Trading Tracker backend
 */

import axios from 'axios';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Types
export interface Politician {
  id: number;
  name: string;
  chamber: 'senate' | 'house';
  state: string;
  party: string;
  total_trades?: number;
  recent_trades_30d?: number;
  portfolio_return?: number;
  alpha?: number;
}

export interface Trade {
  id: number;
  politician_id: number;
  ticker: string;
  asset_name: string;
  transaction_type: 'purchase' | 'sale' | 'exchange';
  transaction_date: string;
  disclosure_date: string;
  amount_min: number;
  amount_max: number;
  owner: string;
  source: string;
  politician: Politician;
}

export interface TradeCluster {
  id: number;
  ticker: string;
  cluster_date: string;
  num_politicians: number;
  num_trades: number;
  cluster_score: number;
  transaction_type: 'purchase' | 'sale';
  sector: string;
}

export interface SectorTrend {
  id: number;
  sector: string;
  period_start: string;
  period_end: string;
  total_trades: number;
  total_purchases: number;
  total_sales: number;
  net_flow: number;
  unique_politicians: number;
  trend_score: number;
}

export interface Alert {
  id: number;
  alert_type: string;
  title: string;
  message: string;
  ticker?: string;
  created_at: string;
  is_sent: boolean;
}

export interface DashboardStats {
  total_politicians: number;
  total_trades: number;
  trades_last_30d: number;
  top_clusters: TradeCluster[];
  trending_sectors: SectorTrend[];
  recent_alerts: Alert[];
}

// API Functions

export const getPoliticians = async (params?: {
  chamber?: string;
  state?: string;
  party?: string;
  page?: number;
  page_size?: number;
}): Promise<Politician[]> => {
  const response = await api.get('/api/politicians', { params });
  return response.data;
};

export const getPolitician = async (id: number): Promise<Politician> => {
  const response = await api.get(`/api/politicians/${id}`);
  return response.data;
};

export const getTrades = async (params?: {
  politician_id?: number;
  ticker?: string;
  transaction_type?: string;
  start_date?: string;
  end_date?: string;
  chamber?: string;
  page?: number;
  page_size?: number;
}): Promise<Trade[]> => {
  const response = await api.get('/api/trades', { params });
  return response.data;
};

export const getTrade = async (id: number): Promise<Trade> => {
  const response = await api.get(`/api/trades/${id}`);
  return response.data;
};

export const getTradesClusters = async (params?: {
  ticker?: string;
  min_score?: number;
  page?: number;
  page_size?: number;
}): Promise<TradeCluster[]> => {
  const response = await api.get('/api/clusters', { params });
  return response.data;
};

export const detectClusters = async (params?: {
  lookback_days?: number;
  min_politicians?: number;
}): Promise<any> => {
  const response = await api.post('/api/clusters/detect', null, { params });
  return response.data;
};

export const getSectorTrends = async (params?: {
  sector?: string;
  page?: number;
  page_size?: number;
}): Promise<SectorTrend[]> => {
  const response = await api.get('/api/sectors', { params });
  return response.data;
};

export const analyzeSectors = async (params?: {
  period_days?: number;
}): Promise<any> => {
  const response = await api.post('/api/sectors/analyze', null, { params });
  return response.data;
};

export const getAlerts = async (params?: {
  alert_type?: string;
  is_sent?: boolean;
  page?: number;
  page_size?: number;
}): Promise<Alert[]> => {
  const response = await api.get('/api/alerts', { params });
  return response.data;
};

export const getDashboardStats = async (): Promise<DashboardStats> => {
  const response = await api.get('/api/dashboard');
  return response.data;
};

export const searchPoliticians = async (query: string): Promise<Politician[]> => {
  const response = await api.get('/api/search/politicians', { params: { q: query } });
  return response.data;
};

export const getTopPerformers = async (limit?: number): Promise<any[]> => {
  const response = await api.get('/api/analytics/top-performers', { params: { limit } });
  return response.data;
};

export const getTrendingTickers = async (days?: number, limit?: number): Promise<any[]> => {
  const response = await api.get('/api/analytics/trending-tickers', {
    params: { days, limit },
  });
  return response.data;
};

export const importData = async (source: string): Promise<any> => {
  const response = await api.post(`/api/import/${source}`);
  return response.data;
};

export default api;
