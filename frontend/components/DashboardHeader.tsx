import Link from 'next/link';
import { TrendingUp } from 'lucide-react';

export default function DashboardHeader() {
  return (
    <header className="bg-white shadow-sm">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <TrendingUp className="h-8 w-8 text-primary-600" />
            <div>
              <h1 className="text-2xl font-bold text-gray-900">
                Congressional Trading Tracker
              </h1>
              <p className="text-sm text-gray-500">
                Track and analyze Congressional stock trading disclosures
              </p>
            </div>
          </div>

          <nav className="flex space-x-4">
            <Link
              href="/"
              className="px-3 py-2 rounded-md text-sm font-medium text-gray-700 hover:text-primary-600 hover:bg-gray-100"
            >
              Dashboard
            </Link>
            <Link
              href="/politicians"
              className="px-3 py-2 rounded-md text-sm font-medium text-gray-700 hover:text-primary-600 hover:bg-gray-100"
            >
              Politicians
            </Link>
            <Link
              href="/trades"
              className="px-3 py-2 rounded-md text-sm font-medium text-gray-700 hover:text-primary-600 hover:bg-gray-100"
            >
              Trades
            </Link>
            <Link
              href="/clusters"
              className="px-3 py-2 rounded-md text-sm font-medium text-gray-700 hover:text-primary-600 hover:bg-gray-100"
            >
              Clusters
            </Link>
          </nav>
        </div>
      </div>
    </header>
  );
}
