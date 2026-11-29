import React, { useState, useEffect, useRef } from 'react';
import {
  Search,
  Upload,
  RotateCcw,
  AlertTriangle,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  FileText,
  KeyRound,
} from 'lucide-react';
import { api } from '../services/api';
import type { EmailRecord, DatasetSummary } from '../types';

interface DatasetExplorerProps {
  summary: DatasetSummary | null;
  onDatasetUpdated: (newSummary: DatasetSummary) => void;
}

export const DatasetExplorer: React.FC<DatasetExplorerProps> = ({
  summary,
  onDatasetUpdated,
}) => {
  const [records, setRecords] = useState<EmailRecord[]>([]);
  const [totalRecords, setTotalRecords] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize] = useState(10);
  const [search, setSearch] = useState('');
  const [selectedLabel, setSelectedLabel] = useState('all');
  const [isLoading, setIsLoading] = useState(false);

  // Upload state
  const [adminKey, setAdminKey] = useState<string>('');
  const [isUploading, setIsUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [uploadSuccess, setUploadSuccess] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    // Clear admin credentials from component memory upon unmount
    return () => {
      setAdminKey('');
    };
  }, []);

  const fetchRecords = async (targetPage = page, query = search, label = selectedLabel) => {
    setIsLoading(true);
    try {
      const res = await api.getRecords({
        page: targetPage,
        pageSize,
        search: query,
        label,
      });
      setRecords(res.records);
      setTotalRecords(res.total);
    } catch (err: any) {
      console.error('Error fetching records:', err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchRecords(1, search, selectedLabel);
    setPage(1);
  }, [search, selectedLabel]);

  const handlePageChange = (newPage: number) => {
    setPage(newPage);
    fetchRecords(newPage, search, selectedLabel);
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (!adminKey.trim()) {
      setUploadError('Admin API Key is required to upload custom datasets.');
      if (fileInputRef.current) fileInputRef.current.value = '';
      return;
    }

    if (!file.name.toLowerCase().endsWith('.csv')) {
      setUploadError('Invalid file type. Please upload a .csv file.');
      return;
    }

    if (file.size > 10 * 1024 * 1024) {
      setUploadError('File size exceeds the 10 MB limit.');
      return;
    }

    setIsUploading(true);
    setUploadError(null);
    setUploadSuccess(null);

    try {
      const updatedSummary = await api.uploadDataset(file, adminKey.trim());
      setUploadSuccess(`Successfully ingested "${file.name}" with ${updatedSummary.total} records.`);
      onDatasetUpdated(updatedSummary);
      fetchRecords(1, '', 'all');
      setSearch('');
      setSelectedLabel('all');
    } catch (err: any) {
      setUploadError(err.message || 'Authentication failed: Invalid administrative credentials.');
    } finally {
      setIsUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const handleReset = async () => {
    if (!adminKey.trim()) {
      setUploadError('Admin API Key is required to reset the dataset to baseline.');
      return;
    }

    setIsUploading(true);
    setUploadError(null);
    setUploadSuccess(null);
    try {
      const updatedSummary = await api.resetDataset(adminKey.trim());
      setUploadSuccess('Reset successfully to the default baseline sample corpus.');
      onDatasetUpdated(updatedSummary);
      fetchRecords(1, '', 'all');
      setSearch('');
      setSelectedLabel('all');
    } catch (err: any) {
      setUploadError(err.message || 'Authentication failed: Invalid administrative credentials.');
    } finally {
      setIsUploading(false);
    }
  };

  const totalPages = Math.ceil(totalRecords / pageSize) || 1;

  return (
    <div className="space-y-8 max-w-7xl">
      {/* Page Header */}
      <div>
        <h2 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
          Threat Intelligence Corpus Explorer
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Inspect, search, and manage training payloads active in memory ({summary?.total || 0} total records).
        </p>
      </div>

      {/* CSV Ingestion Zone */}
      <div className="bg-[#111827] border border-white/10 rounded-xl p-6">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 pb-4 border-b border-white/5">
          <div>
            <h3 className="text-sm font-bold uppercase tracking-wider text-white font-mono flex items-center gap-2">
              <Upload className="w-4 h-4 text-indigo-400" />
              Custom Corpus Ingestion
            </h3>
            <p className="text-xs text-slate-400 mt-0.5">
              Import enterprise CSV telemetry. Automatic recognition of ('label'/'text', 'v1'/'v2', 'Category'/'Message').
            </p>
          </div>

          <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3">
            <div className="relative">
              <KeyRound className="w-3.5 h-3.5 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="password"
                placeholder="Admin API Key for dataset operations..."
                value={adminKey}
                onChange={(e) => setAdminKey(e.target.value)}
                className="w-full sm:w-64 pl-8 pr-3 py-2 bg-[#0b0f19] border border-white/10 rounded-lg text-xs font-mono text-white placeholder-slate-600 focus:outline-none focus:border-indigo-500 transition-colors"
              />
            </div>

            <input
              type="file"
              ref={fileInputRef}
              accept=".csv"
              onChange={handleFileUpload}
              className="hidden"
            />
            <button
              onClick={() => fileInputRef.current?.click()}
              disabled={isUploading}
              className="flex items-center justify-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white font-semibold text-xs transition-all shadow-md shrink-0"
            >
              <Upload className="w-3.5 h-3.5" />
              {isUploading ? 'Ingesting Payload...' : 'Upload Threat CSV'}
            </button>

            <button
              onClick={handleReset}
              disabled={isUploading}
              className="flex items-center justify-center gap-1.5 px-3.5 py-2 rounded-lg bg-white/[0.04] hover:bg-white/[0.08] disabled:opacity-50 text-slate-300 text-xs font-mono transition-colors shrink-0"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              Reset to Baseline
            </button>
          </div>
        </div>

        {uploadError && (
          <div className="mt-4 p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center gap-2 font-mono">
            <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0" />
            <span>{uploadError}</span>
          </div>
        )}

        {uploadSuccess && (
          <div className="mt-4 p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-xs flex items-center gap-2 font-mono">
            <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
            <span>{uploadSuccess}</span>
          </div>
        )}
      </div>

      {/* Filter & Search Bar */}
      <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search email body keywords (e.g. 'lottery', 'meeting', 'invoice')..."
            className="w-full pl-10 pr-4 py-2 bg-[#111827] border border-white/10 rounded-lg text-xs font-mono text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500 transition-all"
          />
        </div>

        <div className="flex items-center gap-2 shrink-0">
          <span className="text-xs text-slate-400 font-mono">Filter:</span>
          <select
            value={selectedLabel}
            onChange={(e) => setSelectedLabel(e.target.value)}
            className="bg-[#111827] border border-white/10 rounded-lg px-3 py-2 text-xs font-mono text-slate-200 focus:outline-none focus:border-indigo-500"
          >
            <option value="all">All Records</option>
            <option value="spam">Threats Only (Spam)</option>
            <option value="ham">Benign Only (Ham)</option>
          </select>
        </div>
      </div>

      {/* Records Table */}
      <div className="bg-[#111827] border border-white/10 rounded-xl overflow-hidden shadow-xl">
        <div className="p-4 border-b border-white/5 flex items-center justify-between text-xs font-mono text-slate-400">
          <span>
            Displaying {records.length} of {totalRecords} matching records
          </span>
          <span>
            Page {page} of {totalPages}
          </span>
        </div>

        {isLoading ? (
          <div className="flex items-center justify-center py-20 text-slate-500 font-mono text-xs">
            <div className="w-4 h-4 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin mr-2" />
            Querying corpus database...
          </div>
        ) : records.length === 0 ? (
          <div className="text-center py-16 text-slate-500 space-y-2">
            <FileText className="w-8 h-8 mx-auto text-slate-600" />
            <div className="font-mono text-xs text-slate-400">No records found matching your query.</div>
            <p className="text-[11px] text-slate-600">Try adjusting your search terms or filter criteria.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left font-mono text-xs">
              <thead>
                <tr className="border-b border-white/10 text-slate-400 uppercase text-[11px] bg-white/[0.01]">
                  <th className="py-3 px-4 w-16">ID</th>
                  <th className="py-3 px-4 w-32">Verdict</th>
                  <th className="py-3 px-6">Email Message Payload</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {records.map((rec) => {
                  const isSpam = rec.label.toLowerCase() === 'spam';
                  return (
                    <tr key={rec.id} className="hover:bg-white/[0.02] transition-colors">
                      <td className="py-3.5 px-4 text-slate-500 font-mono">#{rec.id}</td>
                      <td className="py-3.5 px-4">
                        <span
                          className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold font-mono tracking-wider ${
                            isSpam
                              ? 'bg-rose-500/15 text-rose-400 border border-rose-500/30'
                              : 'bg-emerald-500/15 text-emerald-400 border border-emerald-500/30'
                          }`}
                        >
                          {isSpam ? '🚨 SPAM' : '✓ HAM'}
                        </span>
                      </td>
                      <td className="py-3.5 px-6 text-slate-300 leading-relaxed text-xs">
                        {rec.text}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination Footer */}
        <div className="p-4 border-t border-white/5 flex items-center justify-between">
          <button
            onClick={() => handlePageChange(page - 1)}
            disabled={page <= 1 || isLoading}
            className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-white/[0.04] hover:bg-white/[0.08] disabled:opacity-30 text-xs font-mono text-slate-300 transition-colors"
          >
            <ChevronLeft className="w-4 h-4" />
            Previous
          </button>

          <span className="text-xs font-mono text-slate-400">
            {page} / {totalPages}
          </span>

          <button
            onClick={() => handlePageChange(page + 1)}
            disabled={page >= totalPages || isLoading}
            className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-white/[0.04] hover:bg-white/[0.08] disabled:opacity-30 text-xs font-mono text-slate-300 transition-colors"
          >
            Next
            <ChevronRight className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
};
