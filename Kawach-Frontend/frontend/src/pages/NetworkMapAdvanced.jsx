import React, { useState, useEffect } from 'react';
import { Card } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { 
  Play, 
  Pause, 
  Globe2,
  Clock,
  MapPin,
  Activity,
  Zap,
  AlertCircle
} from 'lucide-react';

// API Base URL
const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:3002';

// Enhanced 3D Globe Visualization Component
const Globe3D = ({ connections, isAnimating }) => {
  return (
    <div className="relative w-full h-full bg-gradient-to-b from-background via-background/95 to-card rounded-lg overflow-hidden">
      {/* Animated Globe Background */}
      <div className="absolute inset-0 flex items-center justify-center">
        {/* Globe grid effect */}
        <div className="absolute w-[500px] h-[500px] rounded-full border-2 border-primary/20 animate-pulse" />
        <div className="absolute w-[400px] h-[400px] rounded-full border-2 border-primary/30" />
        <div className="absolute w-[300px] h-[300px] rounded-full border-2 border-primary/40" />
        
        {/* Rotating grid lines */}
        <svg className="absolute w-[500px] h-[500px] animate-spin-slow" style={{ animationDuration: '60s' }}>
          <circle cx="250" cy="250" r="240" fill="none" stroke="hsl(var(--primary))" strokeWidth="0.5" opacity="0.2" />
          <circle cx="250" cy="250" r="200" fill="none" stroke="hsl(var(--primary))" strokeWidth="0.5" opacity="0.2" />
          <circle cx="250" cy="250" r="160" fill="none" stroke="hsl(var(--primary))" strokeWidth="0.5" opacity="0.2" />
          <line x1="250" y1="10" x2="250" y2="490" stroke="hsl(var(--primary))" strokeWidth="0.5" opacity="0.2" />
          <line x1="10" y1="250" x2="490" y2="250" stroke="hsl(var(--primary))" strokeWidth="0.5" opacity="0.2" />
        </svg>

        {/* Central Globe */}
        <div className="absolute w-64 h-64 rounded-full bg-gradient-radial from-primary/20 via-primary/10 to-transparent animate-pulse" />
        
        {/* Threat arc animations */}
        {isAnimating && (
          <div className="absolute inset-0">
            {connections.slice(0, 8).map((conn, i) => (
              <div
                key={i}
                className="absolute"
                style={{
                  top: `${20 + Math.random() * 60}%`,
                  left: `${20 + Math.random() * 60}%`,
                  animation: `arcPulse ${2 + Math.random() * 2}s infinite`,
                  animationDelay: `${i * 0.3}s`
                }}
              >
                <div 
                  className={`w-3 h-3 rounded-full ${
                    conn.type === 'threat' ? 'bg-destructive' : 
                    conn.type === 'warning' ? 'bg-warning' : 'bg-success'
                  } shadow-lg`}
                  style={{
                    boxShadow: conn.type === 'threat' 
                      ? '0 0 20px rgba(239, 68, 68, 0.8)' 
                      : conn.type === 'warning'
                      ? '0 0 20px rgba(249, 115, 22, 0.8)'
                      : '0 0 20px rgba(16, 185, 129, 0.8)'
                  }}
                />
              </div>
            ))}
          </div>
        )}

        {/* Indian Navy Target Marker */}
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2">
          <div className="relative">
            <div className="w-8 h-8 rounded-full bg-primary border-2 border-primary-foreground animate-ping absolute" />
            <div className="w-8 h-8 rounded-full bg-primary border-2 border-primary-foreground flex items-center justify-center relative">
              <Globe2 className="h-4 w-4 text-primary-foreground" />
            </div>
          </div>
        </div>
      </div>

      {/* Legend Overlay */}
      <div className="absolute bottom-6 left-6 bg-card/90 backdrop-blur-sm border border-border rounded-lg p-4 shadow-xl">
        <h4 className="text-sm font-semibold mb-3">Legend</h4>
        <div className="space-y-2 text-xs">
          <div className="flex items-center gap-2">
            <div className="w-3 h-3 rounded-full bg-destructive shadow-lg" />
            <span>Critical Threat</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-3 h-3 rounded-full bg-warning shadow-lg" />
            <span>Suspicious Activity</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-3 h-3 rounded-full bg-success shadow-lg" />
            <span>Normal Traffic</span>
          </div>
          <div className="flex items-center gap-2">
            <Globe2 className="h-3 w-3 text-primary" />
            <span>Indian Navy Assets</span>
          </div>
        </div>
      </div>

      {/* Stats Overlay */}
      <div className="absolute top-6 right-6 bg-card/90 backdrop-blur-sm border border-border rounded-lg p-4 shadow-xl min-w-[200px]">
        <h4 className="text-sm font-semibold mb-3 flex items-center gap-2">
          <Activity className="h-4 w-4 text-primary" />
          Live Connections
        </h4>
        <div className="space-y-2">
          <div className="flex justify-between text-xs">
            <span className="text-muted-foreground">Active Threats:</span>
            <span className="font-mono font-bold text-destructive">{connections.filter(c => c.type === 'threat').length}</span>
          </div>
          <div className="flex justify-between text-xs">
            <span className="text-muted-foreground">Warnings:</span>
            <span className="font-mono font-bold text-warning">{connections.filter(c => c.type === 'warning').length}</span>
          </div>
          <div className="flex justify-between text-xs">
            <span className="text-muted-foreground">Normal:</span>
            <span className="font-mono font-bold text-success">{connections.filter(c => c.type === 'normal').length}</span>
          </div>
        </div>
      </div>
    </div>
  );
};

// Helper function to infer attack type from request data
const inferAttackType = (request) => {
  // Check reasons array for attack indicators
  const reasons = request.reasons || [];
  const reasonsStr = reasons.join(' ').toLowerCase();
  
  // Check features for attack patterns
  const features = request.features || {};
  const url = features.url || features.normalizedURL || '';
  const payload = features.payload || '';
  
  // Combine all text for analysis
  const combinedText = `${reasonsStr} ${url} ${payload}`.toLowerCase();
  
  // Attack type inference logic
  if (combinedText.includes('cisc') || combinedText.includes('xss') || combinedText.includes('<script')) {
    return 'Cross Site Scripting (XSS)';
  } else if (combinedText.includes('sql') || combinedText.includes('injection')) {
    return 'SQL Injection';
  } else if (combinedText.includes('ddos') || combinedText.includes('flood')) {
    return 'DDoS Attack';
  } else if (combinedText.includes('port') || combinedText.includes('scan')) {
    return 'Port Scan';
  } else if (combinedText.includes('brute') || combinedText.includes('force')) {
    return 'Brute Force';
  } else {
    return 'Phishing Attack';
  }
};

// Helper function to determine threat type based on anomaly score and classification
const determineThreatType = (request) => {
  const score = request.anomaly_score || 0;
  const classification = request.classification || '';
  
  if (score >= 0.9 || classification === 'critical') {
    return 'threat';
  } else if (score >= 0.7 || classification === 'high' || request.isWarning) {
    return 'warning';
  } else {
    return 'normal';
  }
};

// Transform API data to connection format
const transformRequestToConnection = (request, index) => {
  const ip = request.client_ip || 'Unknown';
  const type = determineThreatType(request);
  const attackType = inferAttackType(request);
  
  return {
    id: request.request_id || index,
    source: {
      lat: 28.6139 + (Math.random() - 0.5) * 30, // Random location for demo
      lon: 77.2090 + (Math.random() - 0.5) * 60,
      city: ip, // Use IP instead of city
      country: ip // Use IP for display
    },
    type,
    attackType,
    confidence: Math.round((request.anomaly_score || 0) * 100),
    timestamp: request.timestamp || new Date().toISOString(),
    ip: ip,
    reasons: request.reasons || []
  };
};

// Fetch real data from backend
const fetchNetworkData = async () => {
  try {
    const [blockedRes, allowedRes] = await Promise.all([
      fetch(`${API_BASE_URL}/admin/requests/blocked`),
      fetch(`${API_BASE_URL}/admin/requests/allowed`)
    ]);

    const blockedData = await blockedRes.json();
    const allowedData = await allowedRes.json();

    // Combine blocked and allowed requests
    const allRequests = [
      ...(blockedData.requests || []),
      ...(allowedData.requests || [])
    ];

    // Transform to connection format
    return allRequests.map((req, idx) => transformRequestToConnection(req, idx));
  } catch (error) {
    console.error('Error fetching network data:', error);
    // Return mock data as fallback
    return generateMockConnections();
  }
};

// Mock data generator (fallback)
const generateMockConnections = () => {
  const locations = [
    { lat: 28.6139, lon: 77.2090, city: '192.168.1.1', country: '192.168.1.1' },
    { lat: 40.7128, lon: -74.0060, city: '45.142.120.23', country: '45.142.120.23' },
    { lat: 51.5074, lon: -0.1278, city: '51.210.45.89', country: '51.210.45.89' },
    { lat: 35.6762, lon: 139.6503, city: '103.45.23.67', country: '103.45.23.67' },
    { lat: -33.8688, lon: 151.2093, city: '185.220.101.45', country: '185.220.101.45' },
    { lat: 1.3521, lon: 103.8198, city: '139.162.45.78', country: '139.162.45.78' },
    { lat: 55.7558, lon: 37.6173, city: '93.184.216.34', country: '93.184.216.34' },
    { lat: 39.9042, lon: 116.4074, city: '203.0.113.45', country: '203.0.113.45' },
    { lat: 25.2048, lon: 55.2708, city: '198.51.100.78', country: '198.51.100.78' },
    { lat: -23.5505, lon: -46.6333, city: '203.113.45.89', country: '203.113.45.89' }
  ];

  return Array.from({ length: 15 }, (_, i) => {
    const source = locations[Math.floor(Math.random() * locations.length)];
    const types = ['threat', 'warning', 'normal'];
    const type = types[i < 5 ? 0 : i < 10 ? 1 : 2];
    
    return {
      id: i,
      source,
      type,
      attackType: ['Cross Site Scripting (XSS)', 'Phishing Attack', 'Port Scan', 'SQL Injection', 'Brute Force'][Math.floor(Math.random() * 5)],
      confidence: 60 + Math.floor(Math.random() * 40),
      timestamp: new Date(Date.now() - Math.random() * 3600000).toISOString(),
      ip: source.city,
      reasons: ['Anomaly detected']
    };
  });
};

export const NetworkMapAdvanced = () => {
  const [connections, setConnections] = useState([]);
  const [isAnimating, setIsAnimating] = useState(true);
  const [timeRange, setTimeRange] = useState('1h');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Initial data fetch
  useEffect(() => {
    const loadData = async () => {
      setLoading(true);
      setError(null);
      try {
        const data = await fetchNetworkData();
        setConnections(data);
      } catch (err) {
        console.error('Failed to load network data:', err);
        setError('Failed to load network data');
        setConnections(generateMockConnections());
      } finally {
        setLoading(false);
      }
    };
    
    loadData();
  }, []);

  // Auto-refresh data
  useEffect(() => {
    if (!isAnimating) return;

    const interval = setInterval(async () => {
      try {
        const data = await fetchNetworkData();
        setConnections(data);
      } catch (err) {
        console.error('Failed to refresh network data:', err);
      }
    }, 5000); // Refresh every 5 seconds

    return () => clearInterval(interval);
  }, [isAnimating]);

  return (
    <div className="space-y-6 p-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight flex items-center gap-3">
            <Globe2 className="h-8 w-8 text-primary" />
            Global Threat Intelligence Map
          </h1>
          <p className="text-muted-foreground mt-1">
            Real-time 3D visualization of network threats targeting Indian Navy infrastructure
          </p>
        </div>
        <div className="flex gap-2">
          <Button
            variant={isAnimating ? 'default' : 'outline'}
            onClick={() => setIsAnimating(!isAnimating)}
            disabled={loading}
          >
            {isAnimating ? <Pause className="h-4 w-4 mr-2" /> : <Play className="h-4 w-4 mr-2" />}
            {isAnimating ? 'Pause' : 'Resume'}
          </Button>
        </div>
      </div>

      {/* Error Alert */}
      {error && (
        <Card className="p-4 border-destructive/30 bg-destructive/5">
          <div className="flex items-center gap-2 text-destructive">
            <AlertCircle className="h-5 w-5" />
            <span className="font-medium">{error}</span>
          </div>
        </Card>
      )}

      {/* Loading State */}
      {loading && (
        <Card className="p-6">
          <div className="flex items-center justify-center h-[700px]">
            <div className="text-center space-y-4">
              <div className="w-12 h-12 border-4 border-primary border-t-transparent rounded-full animate-spin mx-auto" />
              <p className="text-muted-foreground">Loading network data...</p>
            </div>
          </div>
        </Card>
      )}

      {/* Time Range Selector */}
      {!loading && (
        <Tabs value={timeRange} onValueChange={setTimeRange}>
          <TabsList>
            <TabsTrigger value="1h">
              <Clock className="h-4 w-4 mr-2" />
              Last Hour
            </TabsTrigger>
            <TabsTrigger value="24h">Last 24 Hours</TabsTrigger>
            <TabsTrigger value="7d">Last 7 Days</TabsTrigger>
          </TabsList>

          <TabsContent value={timeRange} className="mt-4">
            {/* 3D Globe Container */}
            <Card className="p-0 border-2 border-border overflow-hidden">
              <div className="relative w-full h-[700px]">
                <Globe3D connections={connections} isAnimating={isAnimating} />
              </div>
            </Card>
          </TabsContent>
        </Tabs>
      )}

      {/* Recent Threat Origins */}
      {!loading && (
        <Card className="p-6">
          <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
            <Zap className="h-5 w-5 text-primary" />
            Recent Threat Origins
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
            {connections.slice(0, 6).map((conn) => (
              <div key={conn.id} className="p-4 rounded-lg border border-border hover:bg-muted/50 transition-colors">
                <div className="flex items-start justify-between mb-2">
                  <div className="flex items-center gap-2">
                    <MapPin className="h-4 w-4 text-primary" />
                    <span className="font-mono font-medium text-sm">{conn.ip}</span>
                  </div>
                  <Badge 
                    variant={conn.type === 'threat' ? 'destructive' : conn.type === 'warning' ? 'default' : 'success'}
                    className="text-[10px]"
                  >
                    {conn.type.toUpperCase()}
                  </Badge>
                </div>
                <div className="space-y-1 text-xs text-muted-foreground">
                  <div className="flex justify-between">
                    <span>Source IP:</span>
                    <span className="font-mono font-medium">{conn.ip}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Attack Type:</span>
                    <span className="font-medium">{conn.attackType}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Confidence:</span>
                    <span className="font-mono font-medium">{conn.confidence}%</span>
                  </div>
                  {conn.reasons && conn.reasons.length > 0 && (
                    <div className="mt-2 pt-2 border-t border-border">
                      <span className="text-[10px] text-muted-foreground">
                        {conn.reasons[0]}
                      </span>
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
          {connections.length === 0 && (
            <div className="text-center py-8 text-muted-foreground">
              <AlertCircle className="h-12 w-12 mx-auto mb-2 opacity-50" />
              <p>No threat data available</p>
            </div>
          )}
        </Card>
      )}

      {/* CSS for animations */}
      <style>{`
        @keyframes arcPulse {
          0%, 100% { opacity: 0; transform: scale(0.5); }
          50% { opacity: 1; transform: scale(1.2); }
        }
        
        @keyframes spin-slow {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }
        
        .animate-spin-slow {
          animation: spin-slow 60s linear infinite;
        }
      `}</style>
    </div>
  );
};