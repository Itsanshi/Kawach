import React, { useState, useEffect } from 'react';
import { Card } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import { 
  HeartPulse, 
  Server,
  Database,
  Activity,
  Cpu,
  HardDrive,
  Network,
  CheckCircle2,
  AlertTriangle,
  Loader2,
  AlertCircle
} from 'lucide-react';
import { 
  LineChart, 
  Line, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer
} from 'recharts';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:3002';

const generateSystemData = () => {
  return Array.from({ length: 20 }, (_, i) => ({
    time: `${i}m`,
    cpu: Math.floor(Math.random() * 30) + 40,
    memory: Math.floor(Math.random() * 20) + 60,
    network: Math.floor(Math.random() * 40) + 30
  }));
};

export const SystemHealth = () => {
  const [health, setHealth] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [systemData] = useState(generateSystemData());
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchHealthData();
    fetchMetrics();
  }, []);

  const fetchHealthData = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/system/health`);
      if (!response.ok) {
        throw new Error('Failed to fetch system health');
      }
      const data = await response.json();
      setHealth(data);
    } catch (err) {
      setError(err.message);
      // Set default health state for fallback display
      setHealth({
        status: 'unknown',
        timestamp: new Date().toISOString(),
        services: [],
        healthy_count: 0,
        total_services: 0
      });
    } finally {
      setLoading(false);
    }
  };

  const fetchMetrics = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/system/metrics`);
      if (!response.ok) {
        throw new Error('Failed to fetch system metrics');
      }
      const data = await response.json();
      setMetrics(data);
    } catch (err) {
      console.error("Failed to fetch system metrics:", err);
    }
  };

  return (
    <div className="space-y-6 p-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold tracking-tight">System Health Monitor</h1>
        <p className="text-muted-foreground mt-1">
          Real-time infrastructure and service status monitoring
        </p>
      </div>

      {/* Loading State */}
      {loading && (
        <Card className="p-12">
          <div className="flex items-center justify-center gap-3">
            <Loader2 className="h-6 w-6 animate-spin text-primary" />
            <p className="text-muted-foreground">Loading system health...</p>
          </div>
        </Card>
      )}

      {/* Error State */}
      {error && !loading && (
        <Card className="p-6 border-destructive/30 bg-destructive/5">
          <div className="flex items-center gap-3">
            <AlertCircle className="h-5 w-5 text-destructive" />
            <div>
              <p className="font-semibold text-destructive">Failed to Load System Health</p>
              <p className="text-sm text-muted-foreground">{error}</p>
              <button 
                onClick={fetchHealthData}
                className="text-sm text-primary hover:underline mt-2"
              >
                Retry
              </button>
            </div>
          </div>
        </Card>
      )}

      {/* Main Content */}
      {!loading && health && (
        <>
          {/* Overall Status */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <Card className={`p-4 border-2 ${health.status === 'healthy' ? 'border-green-500/30 bg-green-500/5' : 'border-destructive/30 bg-destructive/5'}`}>
              <div className="flex items-center justify-between">
                <div>
                  <div className="text-sm text-muted-foreground mb-1">System Status</div>
                  <Badge variant={health.status === 'healthy' ? 'default' : 'destructive'} className="text-sm">
                    <CheckCircle2 className="h-3 w-3 mr-1" />
                    {health.status.charAt(0).toUpperCase() + health.status.slice(1)}
                  </Badge>
                </div>
                <HeartPulse className={`h-8 w-8 ${health.status === 'healthy' ? 'text-green-500' : 'text-destructive'}`} />
              </div>
            </Card>

            <Card className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <div className="text-sm text-muted-foreground mb-1">Healthy Services</div>
                  <div className="text-2xl font-bold">{health.healthy_count}/{health.total_services}</div>
                </div>
                <Server className="h-8 w-8 text-primary" />
              </div>
            </Card>

            <Card className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <div className="text-sm text-muted-foreground mb-1">Last Updated</div>
                  <div className="text-sm font-mono">{new Date(health.timestamp).toLocaleTimeString()}</div>
                </div>
                <Activity className="h-8 w-8 text-primary" />
              </div>
            </Card>

            <Card className={`p-4 ${health.healthy_count === health.total_services ? 'border-green-500/30 bg-green-500/5' : 'border-warning/30 bg-warning/5'}`}>
              <div className="flex items-center justify-between">
                <div>
                  <div className="text-sm text-muted-foreground mb-1">Services Down</div>
                  <div className="text-2xl font-bold">{health.total_services - health.healthy_count}</div>
                </div>
                <AlertTriangle className={`h-8 w-8 ${health.healthy_count === health.total_services ? 'text-green-500' : 'text-warning'}`} />
              </div>
            </Card>
          </div>

          {/* Resource Utilization Chart */}
          <Card className="p-6">
            <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <Activity className="h-5 w-5 text-primary" />
              Resource Utilization (Last 20 minutes)
            </h3>
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={systemData}>
                <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                <XAxis 
                  dataKey="time" 
                  stroke="hsl(var(--muted-foreground))"
                  style={{ fontSize: '12px' }}
                />
                <YAxis 
                  stroke="hsl(var(--muted-foreground))"
                  style={{ fontSize: '12px' }}
                  label={{ value: 'Usage (%)', angle: -90, position: 'insideLeft' }}
                />
                <Tooltip 
                  contentStyle={{ 
                    backgroundColor: 'hsl(var(--popover))',
                    border: '1px solid hsl(var(--border))',
                    borderRadius: '6px'
                  }}
                />
                <Line 
                  type="monotone" 
                  dataKey="cpu" 
                  stroke="hsl(var(--chart-1))" 
                  strokeWidth={2}
                  name="CPU"
                  dot={false}
                />
                <Line 
                  type="monotone" 
                  dataKey="memory" 
                  stroke="hsl(var(--chart-2))" 
                  strokeWidth={2}
                  name="Memory"
                  dot={false}
                />
                <Line 
                  type="monotone" 
                  dataKey="network" 
                  stroke="hsl(var(--chart-3))" 
                  strokeWidth={2}
                  name="Network"
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </Card>

          {/* Service Status */}
          <Card className="p-6">
            <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <Server className="h-5 w-5 text-primary" />
              Service Status ({health.healthy_count}/{health.total_services})
            </h3>
            <div className="space-y-3">
              {health.services && health.services.map((service, index) => (
                <div key={index} className="flex items-center justify-between p-4 rounded-lg border border-border hover:bg-muted/50 transition-colors">
                  <div className="flex items-center gap-3">
                    <div className={`w-3 h-3 rounded-full ${
                      service.status === 'healthy' ? 'bg-green-500 animate-pulse' : 'bg-destructive animate-pulse'
                    }`} />
                    <div>
                      <p className="font-medium">{service.name}</p>
                      {service.error && (
                        <p className="text-xs text-destructive">{service.error}</p>
                      )}
                    </div>
                  </div>
                  <div className="flex items-center gap-6 text-sm">
                    <div className="text-center">
                      <p className="text-muted-foreground text-xs">Latency</p>
                      <p className="font-mono font-medium">{service.latency_ms}ms</p>
                    </div>
                    <Badge variant={service.status === 'healthy' ? 'default' : 'destructive'}>
                      {service.status}
                    </Badge>
                  </div>
                </div>
              ))}
            </div>
          </Card>

          {/* Infrastructure Details
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Card className="p-6">
              <div className="flex items-center gap-3 mb-4">
                <Cpu className="h-6 w-6 text-primary" />
                <h3 className="font-semibold">Compute Resources</h3>
              </div>
              <div className="space-y-3 text-sm">
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Physical Cores</span>
                  <span className="font-mono font-medium">{metrics?.cpu?.physical_cores || '-'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Logical Cores</span>
                  <span className="font-mono font-medium">{metrics?.cpu?.logical_cores || '-'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">CPU Usage</span>
                  <span className="font-mono font-medium">{metrics?.cpu?.percent?.toFixed(1) || '-'}%</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Load Average (1m)</span>
                  <span className="font-mono font-medium">{metrics?.cpu?.load_average?.["1min"] || '-'}</span>
                </div>
              </div>
            </Card>

            <Card className="p-6">
              <div className="flex items-center gap-3 mb-4">
                <HardDrive className="h-6 w-6 text-primary" />
                <h3 className="font-semibold">Memory & Storage</h3>
              </div>
              <div className="space-y-3 text-sm">
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Total RAM</span>
                  <span className="font-mono font-medium">{metrics?.memory?.total_gb?.toFixed(2) || '-'} GB</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Used RAM</span>
                  <span className="font-mono font-medium">{metrics?.memory?.used_gb?.toFixed(2) || '-'} GB ({metrics?.memory?.percent?.toFixed(1) || '-'}%)</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Available RAM</span>
                  <span className="font-mono font-medium">{metrics?.memory?.available_gb?.toFixed(2) || '-'} GB</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Disk Usage</span>
                  <span className="font-mono font-medium">{metrics?.disk?.used_gb?.toFixed(2) || '-'} TB / {(metrics?.disk?.total_gb / 1024)?.toFixed(2) || '-'} TB</span>
                </div>
              </div>
            </Card>

            <Card className="p-6">
              <div className="flex items-center gap-3 mb-4">
                <Network className="h-6 w-6 text-primary" />
                <h3 className="font-semibold">Network</h3>
              </div>
              <div className="space-y-3 text-sm">
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Bytes Sent</span>
                  <span className="font-mono font-medium">{metrics?.network?.bytes_sent ? (metrics.network.bytes_sent / (1024 ** 3)).toFixed(2) : '-'} GB</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Bytes Received</span>
                  <span className="font-mono font-medium">{metrics?.network?.bytes_recv ? (metrics.network.bytes_recv / (1024 ** 3)).toFixed(2) : '-'} GB</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Packets Sent</span>
                  <span className="font-mono font-medium">{metrics?.network?.packets_sent?.toLocaleString() || '-'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Packets Received</span>
                  <span className="font-mono font-medium">{metrics?.network?.packets_recv?.toLocaleString() || '-'}</span>
                </div>
              </div>
            </Card>
          </div> */}
        </>
      )}
    </div>
  );
};