import React, { useState, useEffect } from 'react';
import { Card } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import { Input } from '../components/ui/input';
import { 
  FileText, 
  Download,
  TrendingUp,
  TrendingDown,
  AlertCircle,
  Loader2,
  Filter,
  Calendar,
  Database,
  Shield,
  Activity
} from 'lucide-react';
import { 
  BarChart, 
  Bar,
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer,
  Legend,
  PieChart,
  Pie,
  Cell
} from 'recharts';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:3002';

const COLORS = ['#10b981', '#3b82f6', '#f59e0b', '#ef4444'];

export const Reports = () => {
  const [summary, setSummary] = useState(null);
  const [asyncDetections, setAsyncDetections] = useState(null);
  const [datasets, setDatasets] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  // Filters
  const [detectionDate, setDetectionDate] = useState(new Date().toISOString().split('T')[0]);
  const [datasetFilter, setDatasetFilter] = useState('');

  useEffect(() => {
    fetchReportsData();
  }, [detectionDate]);

  const fetchReportsData = async () => {
    setLoading(true);
    setError(null);
    
    try {
      const [summaryRes, detectionsRes, datasetsRes] = await Promise.all([
        fetch(`${API_BASE_URL}/reports/summary`),
        fetch(`${API_BASE_URL}/reports/async-detections?date=${detectionDate}&limit=100`),
        fetch(`${API_BASE_URL}/reports/datasets`)
      ]);

      if (!summaryRes.ok || !detectionsRes.ok || !datasetsRes.ok) {
        throw new Error('Failed to fetch reports data');
      }

      const summaryData = await summaryRes.json();
      const detectionsData = await detectionsRes.json();
      const datasetsData = await datasetsRes.json();

      setSummary(summaryData);
      setAsyncDetections(detectionsData);
      setDatasets(datasetsData);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const filteredDatasets = datasets?.datasets?.filter(ds => 
    datasetFilter === '' || ds.filename.toLowerCase().includes(datasetFilter.toLowerCase())
  ) || [];

  const detectionChartData = summary ? [
    { name: 'Blocked', value: summary.requests.blocked, color: '#ef4444' },
    { name: 'Allowed', value: summary.requests.allowed, color: '#10b981' },
    { name: 'Correlated', value: summary.requests.correlated, color: '#f59e0b' }
  ] : [];

  const asyncTypeData = asyncDetections?.detections ? [
    { 
      name: 'DDoS Attacks', 
      count: asyncDetections.detections.filter(d => d.ddos_detection?.prediction === "1").length 
    },
    { 
      name: 'Portscan Attacks', 
      count: asyncDetections.detections.filter(d => d.portscan_detection?.prediction === "1").length 
    },
    { 
      name: 'Alerts', 
      count: asyncDetections.detections.filter(d => d.alert).length 
    },
    { 
      name: 'Safe Traffic', 
      count: asyncDetections.detections.filter(d => d.ddos_detection?.prediction === "0" && d.portscan_detection?.prediction === "0" && !d.alert).length 
    }
  ] : [];
  return (
    <div className="space-y-6 p-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Reports & Metrics</h1>
          <p className="text-muted-foreground mt-1">
            System analytics, detection reports, and dataset statistics
          </p>
        </div>
        <Button onClick={() => window.print()}>
          <Download className="h-4 w-4 mr-2" />
          Export Report
        </Button>
      </div>

      {/* Loading State */}
      {loading && (
        <Card className="p-12">
          <div className="flex items-center justify-center gap-3">
            <Loader2 className="h-6 w-6 animate-spin text-primary" />
            <p className="text-muted-foreground">Loading reports...</p>
          </div>
        </Card>
      )}

      {/* Error State */}
      {error && !loading && (
        <Card className="p-6 border-destructive/30 bg-destructive/5">
          <div className="flex items-center gap-3">
            <AlertCircle className="h-5 w-5 text-destructive" />
            <div>
              <p className="font-semibold text-destructive">Failed to Load Reports</p>
              <p className="text-sm text-muted-foreground">{error}</p>
            </div>
          </div>
        </Card>
      )}

      {/* Main Content */}
      {!loading && summary && (
        <>
          {/* Summary Cards */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <Card className="p-4 border-2 border-destructive/30 bg-destructive/5">
              <div className="flex items-center gap-2 mb-2">
                <Shield className="h-4 w-4 text-destructive" />
                <div className="text-sm text-muted-foreground">Blocked Requests</div>
              </div>
              <div className="text-2xl font-bold mb-1">{summary.requests.blocked}</div>
              <div className="text-xs text-muted-foreground">
                {((summary.requests.blocked / summary.requests.total) * 100).toFixed(1)}% of total
              </div>
            </Card>
            
            <Card className="p-4 border-2 border-green-500/30 bg-green-500/5">
              <div className="flex items-center gap-2 mb-2">
                <Activity className="h-4 w-4 text-green-700" />
                <div className="text-sm text-muted-foreground">Allowed Requests</div>
              </div>
              <div className="text-2xl font-bold mb-1">{summary.requests.allowed}</div>
              <div className="text-xs text-muted-foreground">
                {((summary.requests.allowed / summary.requests.total) * 100).toFixed(1)}% of total
              </div>
            </Card>

            <Card className="p-4 border-2 border-primary/30 bg-primary/5">
              <div className="flex items-center gap-2 mb-2">
                <AlertCircle className="h-4 w-4 text-primary" />
                <div className="text-sm text-muted-foreground">Async Detections</div>
              </div>
              <div className="text-2xl font-bold mb-1">{summary.async_detections.total}</div>
              <div className="text-xs text-muted-foreground">
                {summary.async_detections.alerts} alerts
              </div>
            </Card>

            <Card className="p-4">
              <div className="flex items-center gap-2 mb-2">
                <Database className="h-4 w-4 text-muted-foreground" />
                <div className="text-sm text-muted-foreground">Datasets</div>
              </div>
              <div className="text-2xl font-bold mb-1">{summary.datasets.count}</div>
              <div className="text-xs text-muted-foreground">
                Available logs
              </div>
            </Card>
          </div>

          {/* Requests Distribution Chart */}
          <Card className="p-6">
            <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <Activity className="h-5 w-5 text-primary" />
              Request Distribution
            </h3>
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div>
                <ResponsiveContainer width="100%" height={300}>
                  <PieChart>
                    <Pie
                      data={detectionChartData}
                      cx="50%"
                      cy="50%"
                      labelLine={false}
                      label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
                      outerRadius={100}
                      fill="#8884d8"
                      dataKey="value"
                    >
                      {detectionChartData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="space-y-4 flex flex-col justify-center">
                <div className="flex justify-between items-center p-3 rounded-lg bg-destructive/5 border border-destructive/30">
                  <span className="text-sm font-medium">Blocked</span>
                  <span className="text-lg font-bold">{summary.requests.blocked}</span>
                </div>
                <div className="flex justify-between items-center p-3 rounded-lg bg-green-500/5 border border-green-500/30">
                  <span className="text-sm font-medium">Allowed</span>
                  <span className="text-lg font-bold">{summary.requests.allowed}</span>
                </div>
                <div className="flex justify-between items-center p-3 rounded-lg bg-primary/5 border border-primary/30">
                  <span className="text-sm font-medium">Correlated</span>
                  <span className="text-lg font-bold">{summary.requests.correlated}</span>
                </div>
                <div className="flex justify-between items-center p-3 rounded-lg bg-muted border border-border">
                  <span className="text-sm font-medium">Total</span>
                  <span className="text-lg font-bold">{summary.requests.total}</span>
                </div>
              </div>
            </div>
          </Card>

          {/* Async Detections Section */}
          <Card className="p-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold flex items-center gap-2">
                <Shield className="h-5 w-5 text-primary" />
                Async Detections
              </h3>
              <div className="flex gap-2">
                <div className="flex items-center gap-2">
                  <Calendar className="h-4 w-4 text-muted-foreground" />
                  <Input
                    type="date"
                    value={detectionDate}
                    onChange={(e) => setDetectionDate(e.target.value)}
                    className="w-40"
                  />
                </div>
                <Button size="sm" onClick={fetchReportsData}>
                  Refresh
                </Button>
              </div>
            </div>

            {asyncDetections && (
              <>
                <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
                  <Card className="p-4 bg-muted/50">
                    <div className="text-sm text-muted-foreground mb-1">Total Detections</div>
                    <div className="text-2xl font-bold">{asyncDetections.count}</div>
                  </Card>
                  <Card className="p-4 bg-destructive/5">
                    <div className="text-sm text-muted-foreground mb-1">DDoS Attacks</div>
                    <div className="text-2xl font-bold">{asyncDetections.ddos_attacks}</div>
                  </Card>
                  <Card className="p-4 bg-destructive/5">
                    <div className="text-sm text-muted-foreground mb-1">Portscan Attacks</div>
                    <div className="text-2xl font-bold">{asyncDetections.portscan_attacks}</div>
                  </Card>
                  <Card className="p-4 bg-primary/5">
                    <div className="text-sm text-muted-foreground mb-1">Alerts</div>
                    <div className="text-2xl font-bold">{asyncDetections.alerts}</div>
                  </Card>
                </div>

                {asyncTypeData.length > 0 && (
                  <div className="mb-6">
                    <ResponsiveContainer width="100%" height={300}>
                      <BarChart data={asyncTypeData}>
                        <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                        <XAxis 
                          dataKey="name" 
                          stroke="hsl(var(--muted-foreground))"
                          style={{ fontSize: '12px' }}
                        />
                        <YAxis 
                          stroke="hsl(var(--muted-foreground))"
                          style={{ fontSize: '12px' }}
                        />
                        <Tooltip 
                          contentStyle={{ 
                            backgroundColor: 'hsl(var(--popover))',
                            border: '1px solid hsl(var(--border))',
                            borderRadius: '6px'
                          }}
                        />
                        <Bar dataKey="count" fill="hsl(var(--primary))" />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                )}

                {/* All Detections Table */}
                <div className="mb-6">
                  <h4 className="text-md font-semibold mb-3 flex items-center gap-2">
                    <Activity className="h-5 w-5 text-primary" />
                    All Detections ({asyncDetections.count})
                  </h4>
                  <div className="border rounded-lg overflow-hidden">
                    <div className="overflow-x-auto max-h-[600px]">
                      <table className="w-full text-sm">
                        <thead className="bg-muted sticky top-0">
                          <tr>
                            <th className="text-left p-3 font-semibold">Timestamp</th>
                            <th className="text-left p-3 font-semibold">Request ID</th>
                            <th className="text-left p-3 font-semibold">Source IP</th>
                            <th className="text-left p-3 font-semibold">Dest IP</th>
                            <th className="text-left p-3 font-semibold">Dest Port</th>
                            <th className="text-left p-3 font-semibold">DDoS Prediction</th>
                            <th className="text-left p-3 font-semibold">DDoS Confidence</th>
                            <th className="text-left p-3 font-semibold">Portscan Prediction</th>
                            <th className="text-left p-3 font-semibold">Portscan Confidence</th>
                            <th className="text-left p-3 font-semibold">Alert</th>
                          </tr>
                        </thead>
                        <tbody>
                          {asyncDetections.detections?.map((detection, idx) => (
                            <tr key={idx} className="border-t border-border hover:bg-muted/50">
                              <td className="p-3 font-mono text-xs whitespace-nowrap">
                                {new Date(detection.timestamp).toLocaleString()}
                              </td>
                              <td className="p-3 font-mono text-xs">{detection.request_id}</td>
                              <td className="p-3 text-xs">{detection.source_ip}</td>
                              <td className="p-3 text-xs">{detection.dest_ip}</td>
                              <td className="p-3">{detection.dest_port}</td>
                              <td className="p-3">
                                <Badge variant={detection.ddos_detection?.prediction === "1" ? "destructive" : "secondary"}>
                                  {detection.ddos_detection?.prediction === "1" ? "Attack" : "Safe"}
                                </Badge>
                              </td>
                              <td className="p-3">
                                <span className={`font-semibold ${detection.ddos_detection?.prediction === "1" ? "text-destructive" : "text-green-700"}`}>
                                  {(detection.ddos_detection?.confidence * 100).toFixed(1)}%
                                </span>
                              </td>
                              <td className="p-3">
                                <Badge variant={detection.portscan_detection?.prediction === "1" ? "destructive" : "secondary"}>
                                  {detection.portscan_detection?.prediction === "1" ? "Attack" : "Safe"}
                                </Badge>
                              </td>
                              <td className="p-3">
                                <span className={`font-semibold ${detection.portscan_detection?.prediction === "1" ? "text-destructive" : "text-green-700"}`}>
                                  {(detection.portscan_detection?.confidence * 100).toFixed(1)}%
                                </span>
                              </td>
                              <td className="p-3">
                                {detection.alert ? (
                                  <Badge variant="destructive">Alert</Badge>
                                ) : (
                                  <span className="text-muted-foreground">-</span>
                                )}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>

                {/* DDoS Attacks Table */}
                {asyncDetections.detections?.some(d => d.ddos_detection?.prediction === "1") && (
                  <div className="mb-6">
                    <h4 className="text-md font-semibold mb-3 flex items-center gap-2">
                      <Shield className="h-5 w-5 text-destructive" />
                      DDoS Attacks ({asyncDetections.detections.filter(d => d.ddos_detection?.prediction === "1").length})
                    </h4>
                    <div className="border rounded-lg overflow-hidden">
                      <div className="overflow-x-auto max-h-96">
                        <table className="w-full text-sm">
                          <thead className="bg-destructive/10">
                            <tr>
                              <th className="text-left p-3 font-semibold">Timestamp</th>
                              <th className="text-left p-3 font-semibold">Request ID</th>
                              <th className="text-left p-3 font-semibold">Source IP</th>
                              <th className="text-left p-3 font-semibold">Dest Port</th>
                              <th className="text-left p-3 font-semibold">Confidence</th>
                              <th className="text-left p-3 font-semibold">Status</th>
                            </tr>
                          </thead>
                          <tbody>
                            {asyncDetections.detections.filter(d => d.ddos_detection?.prediction === "1").map((detection, idx) => (
                              <tr key={idx} className="border-t border-border hover:bg-muted/50">
                                <td className="p-3 font-mono text-xs">
                                  {new Date(detection.timestamp).toLocaleString()}
                                </td>
                                <td className="p-3 font-mono text-xs">{detection.request_id}</td>
                                <td className="p-3 text-xs">{detection.source_ip}</td>
                                <td className="p-3">{detection.dest_port}</td>
                                <td className="p-3">
                                  <span className="font-semibold text-destructive">
                                    {(detection.ddos_detection?.confidence * 100).toFixed(1)}%
                                  </span>
                                </td>
                                <td className="p-3">
                                  <Badge variant="destructive">DDoS Attack Detected</Badge>
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  </div>
                )}

                {/* Portscan Attacks Table */}
                {asyncDetections.detections?.some(d => d.portscan_detection?.prediction === "1") && (
                  <div className="mb-6">
                    <h4 className="text-md font-semibold mb-3 flex items-center gap-2">
                      <Shield className="h-5 w-5 text-destructive" />
                      Portscan Attacks ({asyncDetections.detections.filter(d => d.portscan_detection?.prediction === "1").length})
                    </h4>
                    <div className="border rounded-lg overflow-hidden">
                      <div className="overflow-x-auto max-h-96">
                        <table className="w-full text-sm">
                          <thead className="bg-destructive/10">
                            <tr>
                              <th className="text-left p-3 font-semibold">Timestamp</th>
                              <th className="text-left p-3 font-semibold">Request ID</th>
                              <th className="text-left p-3 font-semibold">Source IP</th>
                              <th className="text-left p-3 font-semibold">Dest Port</th>
                              <th className="text-left p-3 font-semibold">Confidence</th>
                              <th className="text-left p-3 font-semibold">Status</th>
                            </tr>
                          </thead>
                          <tbody>
                            {asyncDetections.detections.filter(d => d.portscan_detection?.prediction === "1").map((detection, idx) => (
                              <tr key={idx} className="border-t border-border hover:bg-muted/50">
                                <td className="p-3 font-mono text-xs">
                                  {new Date(detection.timestamp).toLocaleString()}
                                </td>
                                <td className="p-3 font-mono text-xs">{detection.request_id}</td>
                                <td className="p-3 text-xs">{detection.source_ip}</td>
                                <td className="p-3">{detection.dest_port}</td>
                                <td className="p-3">
                                  <span className="font-semibold text-destructive">
                                    {(detection.portscan_detection?.confidence * 100).toFixed(1)}%
                                  </span>
                                </td>
                                <td className="p-3">
                                  <Badge variant="destructive">Portscan Detected</Badge>
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  </div>
                )}

                {/* No Attacks Found */}
                {!asyncDetections.detections?.some(d => d.ddos_detection?.prediction === "1" || d.portscan_detection?.prediction === "1") && (
                  <div className="p-6 text-center border rounded-lg bg-green-500/5">
                    <p className="text-muted-foreground">No attacks detected in the selected date range</p>
                  </div>
                )}
              </>
            )}
          </Card>

          {/* Datasets Section */}
          <Card className="p-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold flex items-center gap-2">
                <Database className="h-5 w-5 text-primary" />
                Datasets
              </h3>
              <div className="flex items-center gap-2">
                <Filter className="h-4 w-4 text-muted-foreground" />
                <Input
                  type="text"
                  value={datasetFilter}
                  onChange={(e) => setDatasetFilter(e.target.value)}
                  placeholder="Filter datasets..."
                  className="w-64"
                />
              </div>
            </div>

            {datasets && (
              <>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
                  <Card className="p-4 bg-primary/5">
                    <div className="text-sm text-muted-foreground mb-1">Total Datasets</div>
                    <div className="text-2xl font-bold">{datasets.count}</div>
                  </Card>
                  <Card className="p-4 bg-muted/50">
                    <div className="text-sm text-muted-foreground mb-1">Total Size</div>
                    <div className="text-2xl font-bold">
                      {(datasets.total_size_bytes / 1024 / 1024).toFixed(2)} MB
                    </div>
                  </Card>
                  <Card className="p-4 bg-muted/50">
                    <div className="text-sm text-muted-foreground mb-1">Total Rows</div>
                    <div className="text-2xl font-bold">{datasets.total_rows.toLocaleString()}</div>
                  </Card>
                </div>

                <div className="border rounded-lg overflow-hidden">
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead className="bg-muted">
                        <tr>
                          <th className="text-left p-3 font-semibold">Filename</th>
                          <th className="text-left p-3 font-semibold">Date</th>
                          <th className="text-left p-3 font-semibold">Size</th>
                          <th className="text-left p-3 font-semibold">Rows</th>
                          <th className="text-left p-3 font-semibold">Created</th>
                        </tr>
                      </thead>
                      <tbody>
                        {filteredDatasets.map((dataset, idx) => (
                          <tr key={idx} className="border-t border-border hover:bg-muted/50">
                            <td className="p-3 font-mono text-xs">{dataset.filename}</td>
                            <td className="p-3">
                              <Badge variant="outline">{dataset.date}</Badge>
                            </td>
                            <td className="p-3">{(dataset.size_bytes / 1024).toFixed(2)} KB</td>
                            <td className="p-3 font-mono">{dataset.row_count.toLocaleString()}</td>
                            <td className="p-3 text-xs text-muted-foreground">
                              {new Date(dataset.created).toLocaleString()}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </>
            )}
          </Card>
        </>
      )}
    </div>
  );
};