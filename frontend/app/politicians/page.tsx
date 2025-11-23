'use client';

import { useEffect, useState } from 'react';
import { getPoliticians, Politician } from '@/lib/api';
import DashboardHeader from '@/components/DashboardHeader';
import { Users, TrendingUp, Award } from 'lucide-react';

export default function PoliticiansPage() {
  const [politicians, setPoliticians] = useState<Politician[]>([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({
    chamber: '',
    party: '',
    state: '',
  });

  useEffect(() => {
    const fetchPoliticians = async () => {
      try {
        const data = await getPoliticians({
          chamber: filters.chamber || undefined,
          party: filters.party || undefined,
          state: filters.state || undefined,
          page_size: 100,
        });
        setPoliticians(data);
      } catch (err) {
        console.error('Failed to load politicians:', err);
      } finally {
        setLoading(false);
      }
    };

    fetchPoliticians();
  }, [filters]);

  return (
    <div className="min-h-screen bg-gray-50">
      <DashboardHeader />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-6">
          <h1 className="text-3xl font-bold text-gray-900">Politicians</h1>
          <p className="text-gray-600 mt-2">Browse and analyze politician trading activity</p>
        </div>

        {/* Filters */}
        <div className="bg-white rounded-lg shadow p-6 mb-6">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Chamber
              </label>
              <select
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
                value={filters.chamber}
                onChange={(e) => setFilters({ ...filters, chamber: e.target.value })}
              >
                <option value="">All Chambers</option>
                <option value="senate">Senate</option>
                <option value="house">House</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Party
              </label>
              <select
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
                value={filters.party}
                onChange={(e) => setFilters({ ...filters, party: e.target.value })}
              >
                <option value="">All Parties</option>
                <option value="Republican">Republican</option>
                <option value="Democratic">Democratic</option>
                <option value="Independent">Independent</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                State
              </label>
              <input
                type="text"
                placeholder="e.g., CA, TX, NY"
                maxLength={2}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
                value={filters.state}
                onChange={(e) => setFilters({ ...filters, state: e.target.value.toUpperCase() })}
              />
            </div>
          </div>
        </div>

        {/* Politicians List */}
        {loading ? (
          <div className="text-center py-12">
            <div className="text-xl">Loading...</div>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {politicians.map((politician) => (
              <div
                key={politician.id}
                className="bg-white rounded-lg shadow hover:shadow-lg transition-shadow p-6"
              >
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center space-x-2">
                    <Users className="h-5 w-5 text-gray-400" />
                    <span className="text-sm font-medium text-gray-600 uppercase">
                      {politician.chamber}
                    </span>
                  </div>
                  {politician.party && (
                    <span
                      className={`px-2 py-1 text-xs font-medium rounded ${
                        politician.party === 'Republican'
                          ? 'bg-red-100 text-red-800'
                          : politician.party === 'Democratic'
                          ? 'bg-blue-100 text-blue-800'
                          : 'bg-gray-100 text-gray-800'
                      }`}
                    >
                      {politician.party}
                    </span>
                  )}
                </div>

                <h3 className="text-lg font-semibold text-gray-900 mb-2">
                  {politician.name}
                </h3>

                {politician.state && (
                  <p className="text-sm text-gray-600 mb-4">{politician.state}</p>
                )}

                <div className="grid grid-cols-2 gap-4 pt-4 border-t border-gray-200">
                  <div>
                    <div className="flex items-center space-x-1 text-gray-500 mb-1">
                      <TrendingUp className="h-4 w-4" />
                      <span className="text-xs">Total Trades</span>
                    </div>
                    <div className="text-xl font-bold text-gray-900">
                      {politician.total_trades || 0}
                    </div>
                  </div>

                  <div>
                    <div className="flex items-center space-x-1 text-gray-500 mb-1">
                      <Award className="h-4 w-4" />
                      <span className="text-xs">Last 30 Days</span>
                    </div>
                    <div className="text-xl font-bold text-gray-900">
                      {politician.recent_trades_30d || 0}
                    </div>
                  </div>
                </div>

                {politician.alpha !== null && politician.alpha !== undefined && (
                  <div className="mt-4 pt-4 border-t border-gray-200">
                    <div className="flex items-center justify-between">
                      <span className="text-sm text-gray-600">Alpha (vs S&P 500)</span>
                      <span
                        className={`font-semibold ${
                          politician.alpha > 0 ? 'text-green-600' : 'text-red-600'
                        }`}
                      >
                        {politician.alpha > 0 ? '+' : ''}
                        {(politician.alpha * 100).toFixed(2)}%
                      </span>
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}

        {!loading && politicians.length === 0 && (
          <div className="text-center py-12">
            <p className="text-gray-500">No politicians found matching your filters</p>
          </div>
        )}
      </div>
    </div>
  );
}
