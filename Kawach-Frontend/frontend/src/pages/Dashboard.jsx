import React, { useState, useEffect } from 'react';
import { MetricCard } from '../components/MetricCard';
import { ModernPieChart } from '../components/ModernPieChart';
import { Card } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import { ScrollArea } from '../components/ui/scroll-area';
import { 
  Activity, 
  AlertTriangle, 
  Shield, 
  Zap,
  Clock,
  MapPin,
  TrendingUp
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

// API Configuration
const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:3002/api';

// Helper to get time bucket (hourly)
const getTimeBucket = (timestamp) => {
  if (!timestamp) return null;
  const date = new Date(timestamp);
  const hour = date.getHours();
  return `${String(hour).padStart(2, '0')}:00`;
};

// Helper to classify severity
const classifySeverity = (request) => {
  if (request.classification && request.classification !== 'unknown') {
    return request.classification.toLowerCase();
  }
  const score = request.anomaly_score || 0;
  if (score >= 0.9) return 'critical';
  if (score >= 0.7) return 'high';
  if (score >= 0.4) return 'medium';
  return 'low';
};

// Helper to format relative time
const getRelativeTime = (timestamp) => {
  if (!timestamp) return 'Unknown';
  
  const now = new Date();
  const past = new Date(timestamp);
  const diffMs = now - past;
  const diffSeconds = Math.floor(diffMs / 1000);
  const diffMinutes = Math.floor(diffSeconds / 60);
  const diffHours = Math.floor(diffMinutes / 60);
  const diffDays = Math.floor(diffHours / 24);

  if (diffSeconds < 60) {
    return `${diffSeconds}s ago`;
  } else if (diffMinutes < 60) {
    return `${diffMinutes}m ago`;
  } else if (diffHours < 24) {
    return `${diffHours}h ago`;
  } else {
    return `${diffDays}d ago`;
  }
};

// API Helper functions
const fetchBlockedRequests = async () => {
  try {
    const response = await fetch(`${API_BASE_URL}/admin/requests/blocked`);
    if (response.ok) {
      return await response.json();
    }
  } catch (error) {
    console.error('Failed to fetch blocked requests:', error);
  }
  return null;
};

const fetchAllowedRequests = async () => {
  try {
    const response = await fetch(`${API_BASE_URL}/admin/requests/allowed`);
    if (response.ok) {
      return await response.json();
    }
  } catch (error) {
    console.error('Failed to fetch allowed requests:', error);
  }
  return null;
};

const fetchRuleQueue = async () => {
  try {
    const response = await fetch(`${API_BASE_URL}/rules/queue`);
    if (response.ok) {
      return await response.json();
    }
  } catch (error) {
    console.error('Failed to fetch rule queue:', error);
  }
  return null;
};

export const Dashboard = () => {
  const [metrics, setMetrics] = useState({
    requestsPerHour: null,
    anomaliesDetected: null,
    blockedRequests: null,
    falsePositiveRate: null
  });
  
  const [trafficChartData, setTrafficChartData] = useState([
    { time: '00:00', requests: 0, anomalies: 0 },
    { time: '04:00', requests: 0, anomalies: 0 },
    { time: '08:00', requests: 0, anomalies: 0 },
    { time: '12:00', requests: 0, anomalies: 0 },
    { time: '16:00', requests: 0, anomalies: 0 },
    { time: '20:00', requests: 0, anomalies: 0 },
  ]);
  
  const [severityData, setSeverityData] = useState([
    { name: 'Critical', value: 0, color: 'hsl(var(--destructive))' },
    { name: 'High', value: 0, color: 'hsl(var(--warning))' },
    { name: 'Medium', value: 0, color: 'hsl(var(--chart-5))' },
    { name: 'Low', value: 0, color: 'hsl(var(--success))' },
  ]);
  
  const [recentAlerts, setRecentAlerts] = useState([]);
  const [loading, setLoading] = useState(true);

  // Fetch all data on component mount
  useEffect(() => {
    const loadDashboardData = async () => {
      setLoading(true);
      try {
        // Fetch all data in parallel
        const [blocked, allowed, queue] = await Promise.all([
          fetchBlockedRequests(),
          fetchAllowedRequests(),
          fetchRuleQueue()
        ]);

        console.log('API Responses:', { blocked, allowed, queue });

        // Calculate requests in past 48 hours
        const fortyEightHoursAgo = new Date(Date.now() - 172800000);
        let blockedInPeriod = 0;
        let allowedInPeriod = 0;

        // Handle different response structures
        const blockedData = blocked?.data || blocked?.requests || (Array.isArray(blocked) ? blocked : []);
        const allowedData = allowed?.data || allowed?.requests || (Array.isArray(allowed) ? allowed : []);
        
        if (blockedData.length > 0) {
          blockedInPeriod = blockedData.filter(req => {
            const reqTime = new Date(req.timestamp);
            return reqTime > fortyEightHoursAgo;
          }).length;
        }

        if (allowedData.length > 0) {
          allowedInPeriod = allowedData.filter(req => {
            const reqTime = new Date(req.timestamp);
            return reqTime > fortyEightHoursAgo;
          }).length;
        }

        const totalRequestsInPeriod = blockedInPeriod + allowedInPeriod;

        // Get anomalies from queue count - handle different response structures
        const anomaliesCount = queue?.count || queue?.total || (Array.isArray(queue) ? queue.length : 0);

        // Get blocked count - handle different response structures
        const blockedCount = blocked?.count || blocked?.total || (Array.isArray(blocked) ? blocked.length : blockedData.length);

        console.log('Calculated Metrics:', {
          totalRequestsInPeriod,
          anomaliesCount,
          blockedCount,
          blockedDataLength: blockedData.length,
          allowedDataLength: allowedData.length
        });

        // Update metrics
        setMetrics({
          requestsPerHour: totalRequestsInPeriod,
          anomaliesDetected: anomaliesCount,
          blockedRequests: blockedCount,
          falsePositiveRate: null // Placeholder for now
        });

        // Build time-based chart data
        if (blockedData.length > 0 || allowedData.length > 0) {
          const hourMap = new Map();
          
          // Initialize all hours
          for (let h = 0; h < 24; h += 4) {
            const timeStr = `${String(h).padStart(2, '0')}:00`;
            hourMap.set(timeStr, { requests: 0, anomalies: 0 });
          }

          // Map blocked requests (anomalies)
          blockedData.forEach(req => {
            const timeBucket = getTimeBucket(req.timestamp);
            if (timeBucket) {
              if (!hourMap.has(timeBucket)) {
                hourMap.set(timeBucket, { requests: 0, anomalies: 0 });
              }
              const data = hourMap.get(timeBucket);
              data.requests += 1;
              data.anomalies += 1;
            }
          });

          // Map allowed requests (normal traffic)
          allowedData.forEach(req => {
            const timeBucket = getTimeBucket(req.timestamp);
            if (timeBucket) {
              if (!hourMap.has(timeBucket)) {
                hourMap.set(timeBucket, { requests: 0, anomalies: 0 });
              }
              const data = hourMap.get(timeBucket);
              data.requests += 1;
            }
          });

          const chartData = Array.from(hourMap.entries())
            .map(([time, data]) => ({
              time,
              requests: data.requests,
              anomalies: data.anomalies
            }))
            .sort((a, b) => a.time.localeCompare(b.time));
          
          console.log('Chart Data:', chartData);
          setTrafficChartData(chartData);
        }

        // Calculate severity distribution from blocked requests
        if (blockedData.length > 0) {
          const severityCounts = { critical: 0, high: 0, medium: 0, low: 0 };
          
          blockedData.forEach(req => {
            const severity = classifySeverity(req);
            severityCounts[severity] = (severityCounts[severity] || 0) + 1;
          });

          setSeverityData([
            { name: 'Critical', value: severityCounts.critical, color: 'hsl(var(--destructive))' },
            { name: 'High', value: severityCounts.high, color: 'hsl(var(--warning))' },
            { name: 'Medium', value: severityCounts.medium, color: 'hsl(var(--chart-5))' },
            { name: 'Low', value: severityCounts.low, color: 'hsl(var(--success))' },
          ]);

          console.log('Severity Distribution:', severityCounts);

          // Format alerts from blocked requests
          const formattedAlerts = blockedData.slice(0, 5).map((req, index) => ({
            id: index + 1,
            time: getRelativeTime(req.timestamp),
            severity: classifySeverity(req),
            type: req.attack_type || 'Anomaly Detected',
            source: req.client_ip || req.source_ip || 'Unknown',
            confidence: Math.round((req.anomaly_score || 0) * 100)
          }));
          
          console.log('Recent Alerts:', formattedAlerts);
          setRecentAlerts(formattedAlerts);
        }
      } catch (error) {
        console.error('Failed to load dashboard data:', error);
      } finally {
        setLoading(false);
      }
    };

    loadDashboardData();

    // Refresh data every 30 seconds
    const interval = setInterval(loadDashboardData, 30000);
    return () => clearInterval(interval);
  }, []);

  const getSeverityVariant = (severity) => {
    switch (severity) {
      case 'critical': return 'destructive';
      case 'high': return 'warning';
      case 'medium': return 'default';
      default: return 'outline';
    }
  };

  return (
    <div className="space-y-6 p-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Command Center</h1>
        <p className="text-muted-foreground mt-1">
          Real-time network anomaly detection and monitoring
        </p>
      </div>

      {/* KPI Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          title="Requests/Hour"
          value={metrics.requestsPerHour ?? '--'}
          trend={metrics.requestsPerHour ? "up" : null}
          trendValue={metrics.requestsPerHour ? "+12%" : null}
          icon={Activity}
          variant="primary"
        />
        <MetricCard
          title="Anomalies Detected"
          value={metrics.anomaliesDetected ?? '--'}
          trend={metrics.anomaliesDetected ? "down" : null}
          trendValue={metrics.anomaliesDetected ? "-8%" : null}
          icon={AlertTriangle}
          variant="warning"
        />
        <MetricCard
          title="Blocked Requests"
          value={metrics.blockedRequests ?? '--'}
          trend={metrics.blockedRequests ? "up" : null}
          trendValue={metrics.blockedRequests ? "+5%" : null}
          icon={Shield}
          variant="destructive"
        />
        <MetricCard
          title="False Positive Rate"
          value={metrics.falsePositiveRate ?? '--'}
          unit="%"
          trend={metrics.falsePositiveRate ? "down" : null}
          trendValue={metrics.falsePositiveRate ? "-0.3%" : null}
          icon={Zap}
          variant="success"
        />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Traffic Trend */}
        <Card className="col-span-2 p-6">
          <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
            <TrendingUp className="h-5 w-5 text-primary" />
            Network Traffic & Anomalies (24h)
          </h3>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={trafficChartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
              <XAxis 
                dataKey="time" 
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
              <Line 
                type="monotone" 
                dataKey="requests" 
                stroke="hsl(var(--primary))" 
                strokeWidth={2}
                dot={false}
              />
              <Line 
                type="monotone" 
                dataKey="anomalies" 
                stroke="hsl(var(--destructive))" 
                strokeWidth={2}
                dot={{ fill: 'hsl(var(--destructive))' }}
              />
            </LineChart>
          </ResponsiveContainer>
        </Card>

        {/* Severity Distribution */}
        <Card className="p-6">
          <h3 className="text-lg font-semibold mb-4">Severity Distribution</h3>
          <ModernPieChart data={severityData} />
        </Card>
      </div>

      {/* Recent Alerts & Baseline Status */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Recent Alerts Feed */}
        <Card className="col-span-2 p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold flex items-center gap-2">
              <AlertTriangle className="h-5 w-5 text-warning" />
              Recent Alerts
            </h3>
            <Badge variant="outline" className="font-mono">
              {loading ? 'Loading...' : 'Live Feed'}
            </Badge>
          </div>
          <ScrollArea className="h-[300px]">
            <div className="space-y-3">
              {recentAlerts.length > 0 ? (
                recentAlerts.map((alert) => (
                  <div
                    key={alert.id}
                    className="flex items-start gap-3 p-3 rounded-lg border border-border hover:bg-muted/50 transition-colors cursor-pointer"
                  >
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1">
                        <Badge variant={getSeverityVariant(alert.severity)} className="text-[10px]">
                          {alert.severity.toUpperCase()}
                        </Badge>
                        <span className="text-xs text-muted-foreground flex items-center gap-1">
                          <Clock className="h-3 w-3" />
                          {alert.time}
                        </span>
                      </div>
                      <p className="font-medium text-sm">{alert.type}</p>
                      <div className="flex items-center gap-3 mt-1 text-xs text-muted-foreground">
                        <span className="flex items-center gap-1">
                          <MapPin className="h-3 w-3" />
                          {alert.source}
                        </span>
                        <span className="font-mono">Confidence: {alert.confidence}%</span>
                      </div>
                    </div>
                  </div>
                ))
              ) : (
                <div className="text-center py-8 text-muted-foreground">
                  {loading ? 'Loading alerts...' : 'No recent alerts'}
                </div>
              )}
            </div>
          </ScrollArea>
        </Card>

        {/* Baseline Status */}
        <Card className="p-6">
          <h3 className="text-lg font-semibold mb-4">Current Baseline</h3>
          <div className="space-y-4">
            <div className="space-y-2">
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Model Version</span>
                <span className="font-mono font-medium">v3.2.1</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Training Data</span>
                <span className="font-mono font-medium">30 days</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Accuracy</span>
                <span className="font-mono font-medium text-success">96.8%</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Last Updated</span>
                <span className="font-mono font-medium">2h ago</span>
              </div>
            </div>

            <div className="pt-4 border-t border-border space-y-3">
              <div>
                <div className="flex justify-between text-sm mb-1">
                  <span className="text-muted-foreground">Detection Rate</span>
                  <span className="font-mono">94%</span>
                </div>
                <div className="h-2 bg-muted rounded-full overflow-hidden">
                  <div className="h-full bg-success" style={{ width: '94%' }} />
                </div>
              </div>
              <div>
                <div className="flex justify-between text-sm mb-1">
                  <span className="text-muted-foreground">Model Confidence</span>
                  <span className="font-mono">91%</span>
                </div>
                <div className="h-2 bg-muted rounded-full overflow-hidden">
                  <div className="h-full bg-primary" style={{ width: '91%' }} />
                </div>
              </div>
            </div>

            <Badge variant="success" className="w-full justify-center py-2">
              <span className="w-2 h-2 rounded-full bg-current mr-2 pulse-glow" />
              {loading ? 'Loading...' : 'Baseline Optimal'}
            </Badge>
          </div>
        </Card>
      </div>
    </div>
  );
};
