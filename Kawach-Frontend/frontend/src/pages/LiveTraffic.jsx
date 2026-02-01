import React, { useState, useEffect } from 'react';
import { Card } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import { ScrollArea } from '../components/ui/scroll-area';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { 
  Activity, 
  TrendingUp,
  Clock,
  Filter
} from 'lucide-react';
import { 
  AreaChart,
  Area,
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
  return `${hour}:00`;
};

// Helper to classify severity
const classifySeverity = (request) => {
  if (request.classification && request.classification !== 'unknown') {
    return request.classification.toLowerCase();
  }
  // Random allocation if no classification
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

  if (diffSeconds < 60) {
    return `${diffSeconds}s ago`;
  } else if (diffMinutes < 60) {
    return `${diffMinutes}m ago`;
  } else {
    return `${diffHours}h ago`;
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

export const LiveTraffic = () => {
  const [timelineData, setTimelineData] = useState([]);
  const [liveEvents, setLiveEvents] = useState([]);
  const [queueSize, setQueueSize] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const loadLiveTrafficData = async () => {
      setLoading(true);
      try {
        // Fetch all data in parallel
        const [blocked, allowed, queue] = await Promise.all([
          fetchBlockedRequests(),
          fetchAllowedRequests(),
          fetchRuleQueue()
        ]);

        // Handle different response structures
        const blockedData = blocked?.requests || blocked?.data || (Array.isArray(blocked) ? blocked : []);
        const allowedData = allowed?.requests || allowed?.data || (Array.isArray(allowed) ? allowed : []);
        
        // Set queue size from count attribute
        const queueCount = queue?.count || queue?.total || 0;
        setQueueSize(queueCount);

        // Build timeline data (hourly buckets)
        const hourMap = new Map();
        for (let i = 0; i < 24; i++) {
          hourMap.set(`${i}:00`, { hour: `${i}:00`, anomalies: 0, blocked: 0 });
        }

        // Map blocked requests to timeline
        blockedData.forEach(req => {
          const bucket = getTimeBucket(req.timestamp);
          if (bucket && hourMap.has(bucket)) {
            const data = hourMap.get(bucket);
            data.anomalies += 1;
            data.blocked += 1;
          }
        });

        // Map allowed requests with high anomaly scores to timeline
        allowedData.forEach(req => {
          if (req.anomaly_score >= 0.6) {
            const bucket = getTimeBucket(req.timestamp);
            if (bucket && hourMap.has(bucket)) {
              const data = hourMap.get(bucket);
              data.anomalies += 1;
            }
          }
        });

        const chartData = Array.from(hourMap.values()).sort((a, b) => 
          parseInt(a.hour) - parseInt(b.hour)
        );
        setTimelineData(chartData);

        // Merge and sort all requests by timestamp
        const blockedEvents = blockedData.map(req => ({
          ...req,
          action: 'Blocked',
          source: 'blocked'
        }));

        const allowedEvents = allowedData.map(req => ({
          ...req,
          action: 'Allowed',
          source: 'allowed'
        }));

        const allEvents = [...blockedEvents, ...allowedEvents]
          .sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp))
          .slice(0, 50); // Show latest 50 events

        // Format events for display
        const formattedEvents = allEvents.map((req, index) => ({
          time: getRelativeTime(req.timestamp),
          type: req.reasons?.[0] || 'Anomaly Detected',
          severity: classifySeverity(req),
          ip: req.client_ip || 'Unknown',
          action: req.action,
          score: req.anomaly_score
        }));

        setLiveEvents(formattedEvents);
      } catch (error) {
        console.error('Failed to load live traffic data:', error);
      } finally {
        setLoading(false);
      }
    };

    loadLiveTrafficData();

    // Refresh data every 10 seconds
    const interval = setInterval(loadLiveTrafficData, 10000);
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
        <h1 className="text-3xl font-bold tracking-tight">Live Traffic Monitor</h1>
        <p className="text-muted-foreground mt-1">
          Real-time network activity and anomaly detection stream
        </p>
      </div>

      {/* Real-time Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card className="p-4 border-2 border-primary/30 bg-primary/5">
          <div className="flex items-center justify-between">
            <div>
              <div className="text-sm text-muted-foreground mb-1">Current RPS</div>
              <div className="text-2xl font-bold">847</div>
            </div>
            <Activity className="h-8 w-8 text-primary animate-pulse" />
          </div>
        </Card>
        <Card className="p-4">
          <div className="text-sm text-muted-foreground mb-1">Active Sessions</div>
          <div className="text-2xl font-bold">1,234</div>
        </Card>
        <Card className="p-4">
          <div className="text-sm text-muted-foreground mb-1">Bandwidth</div>
          <div className="text-2xl font-bold">256 <span className="text-sm">MB/s</span></div>
        </Card>
        <Card className="p-4 border-2 border-warning/30 bg-warning/5">
          <div className="text-sm text-muted-foreground mb-1">Queue Size</div>
          <div className="text-2xl font-bold">{queueSize}</div>
        </Card>
      </div>

      {/* Timeline Chart */}
      <Card className="p-6">
        <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
          <TrendingUp className="h-5 w-5 text-primary" />
          Anomaly Detection Timeline (24h)
        </h3>
        <ResponsiveContainer width="100%" height={300}>
          <AreaChart data={timelineData}>
            <defs>
              <linearGradient id="colorAnomalies" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="hsl(var(--primary))" stopOpacity={0.3}/>
                <stop offset="95%" stopColor="hsl(var(--primary))" stopOpacity={0}/>
              </linearGradient>
              <linearGradient id="colorBlocked" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="hsl(var(--destructive))" stopOpacity={0.3}/>
                <stop offset="95%" stopColor="hsl(var(--destructive))" stopOpacity={0}/>
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
            <XAxis 
              dataKey="hour" 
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
            <Area 
              type="monotone" 
              dataKey="anomalies" 
              stroke="hsl(var(--primary))" 
              strokeWidth={2}
              fill="url(#colorAnomalies)"
              name="Anomalies Detected"
            />
            <Area 
              type="monotone" 
              dataKey="blocked" 
              stroke="hsl(var(--destructive))" 
              strokeWidth={2}
              fill="url(#colorBlocked)"
              name="Blocked"
            />
          </AreaChart>
        </ResponsiveContainer>
      </Card>

      {/* Live Event Stream */}
      <Card className="p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold flex items-center gap-2">
            <Activity className="h-5 w-5 text-primary animate-pulse" />
            Live Event Stream
          </h3>
          <Badge variant="outline" className="font-mono animate-pulse">
            <span className="w-2 h-2 rounded-full bg-success mr-2" />
            {loading ? 'Loading' : 'Live'}
          </Badge>
        </div>
        <ScrollArea className="h-[400px]">
          <div className="space-y-2">
            {liveEvents.length > 0 ? (
              liveEvents.map((event, index) => (
                <div
                  key={index}
                  className="flex items-center gap-4 p-3 rounded-lg border border-border hover:bg-muted/50 transition-colors animate-in fade-in duration-300"
                  style={{ animationDelay: `${index * 20}ms` }}
                >
                  <div className="flex-shrink-0">
                    <div className="text-xs font-mono text-muted-foreground flex items-center gap-1">
                      <Clock className="h-3 w-3" />
                      {event.time}
                    </div>
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <Badge variant={getSeverityVariant(event.severity)} className="text-[10px]">
                        {event.severity.toUpperCase()}
                      </Badge>
                      <span className="font-medium">{event.type}</span>
                    </div>
                    <div className="text-xs text-muted-foreground mt-1">
                      Source: {event.ip} • Score: {event.score?.toFixed(2) || 'N/A'}
                    </div>
                  </div>
                  <div className="flex-shrink-0">
                    <Badge 
                      variant={event.action === 'Blocked' ? 'destructive' : 'outline'} 
                      className="text-[10px]"
                    >
                      {event.action}
                    </Badge>
                  </div>
                </div>
              ))
            ) : (
              <div className="text-center py-8 text-muted-foreground">
                {loading ? 'Loading events...' : 'No events available'}
              </div>
            )}
          </div>
        </ScrollArea>
      </Card>
    </div>
  );
};