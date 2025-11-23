import { SectorTrend } from '@/lib/api';
import { format } from 'date-fns';

interface SectorTrendsListProps {
  trends: SectorTrend[];
}

export default function SectorTrendsList({ trends }: SectorTrendsListProps) {
  return (
    <div className="bg-white rounded-lg shadow">
      <div className="p-6 border-b border-gray-200">
        <h2 className="text-xl font-semibold text-gray-900">Sector Trends</h2>
        <p className="text-sm text-gray-500 mt-1">
          Trading activity by sector
        </p>
      </div>

      <div className="p-6">
        {trends && trends.length > 0 ? (
          <div className="space-y-4">
            {trends.map((trend) => {
              const isBullish = trend.trend_score > 0;
              const absScore = Math.abs(trend.trend_score);

              return (
                <div
                  key={trend.id}
                  className="p-4 border border-gray-200 rounded-lg hover:border-primary-300 transition-colors"
                >
                  <div className="flex items-center justify-between mb-3">
                    <span className="font-semibold text-gray-900">{trend.sector}</span>
                    <span
                      className={`text-sm font-medium ${
                        isBullish ? 'text-green-600' : 'text-red-600'
                      }`}
                    >
                      {isBullish ? '↑' : '↓'} {absScore.toFixed(1)}
                    </span>
                  </div>

                  <div className="grid grid-cols-3 gap-4 text-sm">
                    <div>
                      <div className="text-gray-500">Purchases</div>
                      <div className="font-medium text-gray-900">
                        {trend.total_purchases}
                      </div>
                    </div>
                    <div>
                      <div className="text-gray-500">Sales</div>
                      <div className="font-medium text-gray-900">
                        {trend.total_sales}
                      </div>
                    </div>
                    <div>
                      <div className="text-gray-500">Politicians</div>
                      <div className="font-medium text-gray-900">
                        {trend.unique_politicians}
                      </div>
                    </div>
                  </div>

                  <div className="mt-3 pt-3 border-t border-gray-100">
                    <div className="w-full bg-gray-200 rounded-full h-2">
                      <div
                        className={`h-2 rounded-full ${
                          isBullish ? 'bg-green-500' : 'bg-red-500'
                        }`}
                        style={{ width: `${Math.min(absScore, 100)}%` }}
                      ></div>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        ) : (
          <p className="text-gray-500 text-center py-8">No sector trends available</p>
        )}
      </div>
    </div>
  );
}
