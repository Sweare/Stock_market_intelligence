import { TradeCluster } from '@/lib/api';
import { format } from 'date-fns';
import { TrendingUp, TrendingDown } from 'lucide-react';

interface TradeClustersListProps {
  clusters: TradeCluster[];
}

export default function TradeClustersList({ clusters }: TradeClustersListProps) {
  return (
    <div className="bg-white rounded-lg shadow">
      <div className="p-6 border-b border-gray-200">
        <h2 className="text-xl font-semibold text-gray-900">Top Trade Clusters</h2>
        <p className="text-sm text-gray-500 mt-1">
          Multiple politicians trading the same stock
        </p>
      </div>

      <div className="p-6">
        {clusters && clusters.length > 0 ? (
          <div className="space-y-4">
            {clusters.map((cluster) => {
              const isPurchase = cluster.transaction_type === 'purchase';
              return (
                <div
                  key={cluster.id}
                  className="flex items-center justify-between p-4 border border-gray-200 rounded-lg hover:border-primary-300 transition-colors"
                >
                  <div className="flex items-center space-x-4">
                    <div
                      className={`p-2 rounded-full ${
                        isPurchase ? 'bg-green-100' : 'bg-red-100'
                      }`}
                    >
                      {isPurchase ? (
                        <TrendingUp className="h-5 w-5 text-green-600" />
                      ) : (
                        <TrendingDown className="h-5 w-5 text-red-600" />
                      )}
                    </div>
                    <div>
                      <div className="flex items-center space-x-2">
                        <span className="font-semibold text-gray-900">
                          {cluster.ticker}
                        </span>
                        <span className="text-sm text-gray-500">
                          {cluster.sector}
                        </span>
                      </div>
                      <div className="text-sm text-gray-600 mt-1">
                        {cluster.num_politicians} politicians • {cluster.num_trades} trades
                      </div>
                    </div>
                  </div>

                  <div className="text-right">
                    <div className="text-sm font-medium text-gray-900">
                      Score: {cluster.cluster_score.toFixed(1)}
                    </div>
                    <div className="text-xs text-gray-500 mt-1">
                      {format(new Date(cluster.cluster_date), 'MMM dd, yyyy')}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        ) : (
          <p className="text-gray-500 text-center py-8">No clusters detected</p>
        )}
      </div>
    </div>
  );
}
