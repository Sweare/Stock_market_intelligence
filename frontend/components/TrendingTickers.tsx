'use client';

import { useEffect, useState } from 'react';
import { getTrendingTickers } from '@/lib/api';
import { TrendingUp } from 'lucide-react';

export default function TrendingTickers() {
  const [tickers, setTickers] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchTickers = async () => {
      try {
        const data = await getTrendingTickers(7, 10);
        setTickers(data);
      } catch (err) {
        console.error('Failed to load trending tickers:', err);
      } finally {
        setLoading(false);
      }
    };

    fetchTickers();
  }, []);

  return (
    <div className="bg-white rounded-lg shadow">
      <div className="p-6 border-b border-gray-200">
        <h2 className="text-xl font-semibold text-gray-900">Trending Tickers</h2>
        <p className="text-sm text-gray-500 mt-1">
          Most traded stocks (last 7 days)
        </p>
      </div>

      <div className="p-6">
        {loading ? (
          <p className="text-gray-500 text-center py-8">Loading...</p>
        ) : tickers && tickers.length > 0 ? (
          <div className="space-y-3">
            {tickers.map((ticker, index) => (
              <div
                key={ticker.ticker}
                className="flex items-center justify-between p-3 border border-gray-200 rounded-lg hover:border-primary-300 transition-colors"
              >
                <div className="flex items-center space-x-3">
                  <div className="text-sm font-semibold text-gray-500 w-6">
                    #{index + 1}
                  </div>
                  <div>
                    <div className="font-semibold text-gray-900">{ticker.ticker}</div>
                    <div className="text-sm text-gray-500">
                      {ticker.politician_count} politicians
                    </div>
                  </div>
                </div>

                <div className="text-right">
                  <div className="flex items-center space-x-1 text-green-600">
                    <TrendingUp className="h-4 w-4" />
                    <span className="font-medium">{ticker.trade_count}</span>
                  </div>
                  <div className="text-xs text-gray-500">trades</div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-gray-500 text-center py-8">No trending tickers</p>
        )}
      </div>
    </div>
  );
}
