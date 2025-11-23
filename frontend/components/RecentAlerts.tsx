import { Alert } from '@/lib/api';
import { format } from 'date-fns';
import { AlertCircle, TrendingUp, Activity } from 'lucide-react';

interface RecentAlertsProps {
  alerts: Alert[];
}

export default function RecentAlerts({ alerts }: RecentAlertsProps) {
  const getAlertIcon = (type: string) => {
    switch (type) {
      case 'trade_cluster':
        return TrendingUp;
      case 'sector_trend':
        return Activity;
      default:
        return AlertCircle;
    }
  };

  const getAlertColor = (type: string) => {
    switch (type) {
      case 'trade_cluster':
        return 'text-blue-600 bg-blue-100';
      case 'sector_trend':
        return 'text-purple-600 bg-purple-100';
      default:
        return 'text-gray-600 bg-gray-100';
    }
  };

  return (
    <div className="bg-white rounded-lg shadow">
      <div className="p-6 border-b border-gray-200">
        <h2 className="text-xl font-semibold text-gray-900">Recent Alerts</h2>
        <p className="text-sm text-gray-500 mt-1">
          Notable trading activity
        </p>
      </div>

      <div className="p-6">
        {alerts && alerts.length > 0 ? (
          <div className="space-y-4">
            {alerts.map((alert) => {
              const Icon = getAlertIcon(alert.alert_type);
              const colorClass = getAlertColor(alert.alert_type);

              return (
                <div
                  key={alert.id}
                  className="flex items-start space-x-3 p-3 border border-gray-200 rounded-lg hover:border-primary-300 transition-colors"
                >
                  <div className={`p-2 rounded-full ${colorClass}`}>
                    <Icon className="h-4 w-4" />
                  </div>
                  <div className="flex-1">
                    <h3 className="font-medium text-gray-900">{alert.title}</h3>
                    <p className="text-sm text-gray-600 mt-1">{alert.message}</p>
                    <p className="text-xs text-gray-500 mt-2">
                      {format(new Date(alert.created_at), 'MMM dd, yyyy HH:mm')}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        ) : (
          <p className="text-gray-500 text-center py-8">No recent alerts</p>
        )}
      </div>
    </div>
  );
}
