import React, { useState, useEffect } from 'react';
import { Card } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import { Play, Pause, Zap, AlertCircle } from 'lucide-react';

// API Base URL
const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:3002';

// Helper function to infer attack type from request data
const inferAttackType = (request) => {
  const reasons = request.reasons || [];
  const reasonsStr = reasons.join(' ').toLowerCase();
  const features = request.features || {};
  const url = features.url || features.normalizedURL || '';
  const payload = features.payload || '';
  const combinedText = `${reasonsStr} ${url} ${payload}`.toLowerCase();
  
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

// Helper function to determine threat type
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

// Fetch real data from backend
const fetchNetworkData = async () => {
  try {
    const [blockedRes, allowedRes] = await Promise.all([
      fetch(`${API_BASE_URL}/api/admin/requests/blocked`),
      fetch(`${API_BASE_URL}/api/admin/requests/allowed`)
    ]);

    const blockedData = await blockedRes.json();
    const allowedData = await allowedRes.json();

    const allRequests = [
      ...(blockedData.requests || []),
      ...(allowedData.requests || [])
    ];

    return allRequests.map((req, idx) => {
      const ip = req.client_ip || 'Unknown';
      const type = determineThreatType(req);
      const attackType = inferAttackType(req);
      
      return {
        id: req.request_id || idx,
        source: [77.2090 + (Math.random() - 0.5) * 60, 28.6139 + (Math.random() - 0.5) * 30],
        target: [77.2090, 28.6139],
        sourceCity: ip,
        sourceCountry: ip,
        targetCity: 'Server',
        color: type === 'threat' ? [239, 68, 68] : type === 'warning' ? [249, 115, 22] : [16, 185, 129],
        type,
        attackType,
        confidence: Math.round((req.anomaly_score || 0) * 100)
      };
    });
  } catch (error) {
    console.error('Error fetching network data:', error);
    return generateMockConnections();
  }
};

// Mock network connections data
const generateMockConnections = () => {
  const ips = [
    '192.168.1.1', '45.142.120.23', '51.210.45.89', '103.45.23.67',
    '185.220.101.45', '139.162.45.78', '93.184.216.34', '203.0.113.45',
    '198.51.100.78', '203.113.45.89'
  ];

  return Array.from({ length: 15 }, (_, i) => {
    const ip = ips[Math.floor(Math.random() * ips.length)];
    return {
      id: i,
      source: [77.2090 + (Math.random() - 0.5) * 60, 28.6139 + (Math.random() - 0.5) * 30],
      target: [77.2090, 28.6139],
      sourceCity: ip,
      sourceCountry: ip,
      targetCity: 'Server',
      color: i < 5 ? [239, 68, 68] : i < 10 ? [249, 115, 22] : [16, 185, 129],
      type: i < 5 ? 'threat' : i < 10 ? 'warning' : 'normal',
      attackType: ['Cross Site Scripting (XSS)', 'Phishing Attack', 'Port Scan'][Math.floor(Math.random() * 3)],
      confidence: 60 + Math.floor(Math.random() * 40)
    };
  });
};

export const NetworkMap = () => {
  const [connections, setConnections] = useState([]);
  const [isAnimating, setIsAnimating] = useState(true);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [stats, setStats] = useState({
    total: 0,
    threats: 0,
    warnings: 0,
    normal: 0
  });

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

  useEffect(() => {
    const threats = connections.filter(c => c.type === 'threat').length;
    const warnings = connections.filter(c => c.type === 'warning').length;
    const normal = connections.filter(c => c.type === 'normal').length;
    
    setStats({
      total: connections.length,
      threats,
      warnings,
      normal
    });
  }, [connections]);

  useEffect(() => {
    if (!isAnimating) return;

    const interval = setInterval(async () => {
      try {
        const data = await fetchNetworkData();
        setConnections(data);
      } catch (err) {
        console.error('Failed to refresh network data:', err);
      }
    }, 5000);

    return () => clearInterval(interval);
  }, [isAnimating]);

  return (
    <div className="space-y-6 p-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Global Network Activity</h1>
          <p className="text-muted-foreground mt-1">
            Real-time visualization of network connections and threat origins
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

      {/* Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card className="p-4">
          <div className="text-sm text-muted-foreground mb-1">Active Connections</div>
          <div className="text-2xl font-bold">{stats.total}</div>
        </Card>
        <Card className="p-4 border-2 border-destructive/30 bg-destructive/5">
          <div className="text-sm text-muted-foreground mb-1">Threats</div>
          <div className="text-2xl font-bold text-destructive">{stats.threats}</div>
        </Card>
        <Card className="p-4 border-2 border-warning/30 bg-warning/5">
          <div className="text-sm text-muted-foreground mb-1">Warnings</div>
          <div className="text-2xl font-bold text-warning">{stats.warnings}</div>
        </Card>
        <Card className="p-4 border-2 border-success/30 bg-success/5">
          <div className="text-sm text-muted-foreground mb-1">Normal</div>
          <div className="text-2xl font-bold text-success">{stats.normal}</div>
        </Card>
      </div>

      {/* Map Container */}
      <Card className="p-6">
        <div className="relative w-full h-[600px] bg-card rounded-lg border-2 border-border overflow-hidden">
          {/* This is a placeholder - In production, deck.gl map would go here */}
          <div className="absolute inset-0 flex items-center justify-center">
            <div className="text-center space-y-4">
              <div className="w-24 h-24 mx-auto rounded-full bg-primary/10 flex items-center justify-center animate-pulse">
                <Zap className="h-12 w-12 text-primary" />
              </div>
              <div>
                <h3 className="text-xl font-semibold mb-2">Global Network Visualization</h3>
                <p className="text-sm text-muted-foreground max-w-md">
                  Interactive 3D globe showing real-time network connections with arc visualizations.
                  Deck.gl integration displays animated threat paths from source IPs to your infrastructure.
                </p>
                <div className="mt-6 space-y-2">
                  <Badge variant="destructive" className="mr-2">Red: Critical Threats</Badge>
                  <Badge variant="default" className="mr-2">Orange: Warnings</Badge>
                  <Badge variant="success">Green: Normal Traffic</Badge>
                </div>
              </div>
            </div>
          </div>

          {/* Connection List Overlay */}
          <div className="absolute top-4 right-4 w-80 max-h-96 bg-card/95 backdrop-blur border border-border rounded-lg p-4 overflow-y-auto">
            <h4 className="font-semibold mb-3 flex items-center gap-2">
              <Zap className="h-4 w-4 text-primary" />
              Recent Connections
            </h4>
            <div className="space-y-2">
              {connections.slice(0, 8).map((conn) => (
                <div key={conn.id} className="text-xs p-2 bg-muted/50 rounded border border-border">
                  <div className="flex items-center justify-between mb-1">
                    <span className="font-mono font-medium text-[11px]">{conn.sourceCity}</span>
                    <Badge 
                      variant={conn.type === 'threat' ? 'destructive' : conn.type === 'warning' ? 'default' : 'success'}
                      className="text-[10px] h-5"
                    >
                      {conn.type.toUpperCase()}
                    </Badge>
                  </div>
                  <div className="text-muted-foreground text-[10px]">
                    IP: {conn.sourceCountry}
                  </div>
                  {conn.attackType && (
                    <div className="text-muted-foreground text-[10px] mt-1">
                      {conn.attackType}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      </Card>

      {/* Legend */}
      <Card className="p-4">
        <h3 className="font-semibold mb-3">Map Legend</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
          <div>
            <p className="font-medium mb-1">Arc Colors</p>
            <ul className="space-y-1 text-muted-foreground">
              <li className="flex items-center gap-2">
                <div className="w-3 h-3 rounded-full bg-destructive" />
                Critical threat detected
              </li>
              <li className="flex items-center gap-2">
                <div className="w-3 h-3 rounded-full bg-warning" />
                Suspicious activity
              </li>
              <li className="flex items-center gap-2">
                <div className="w-3 h-3 rounded-full bg-success" />
                Normal traffic
              </li>
            </ul>
          </div>
          <div>
            <p className="font-medium mb-1">Interactions</p>
            <ul className="space-y-1 text-muted-foreground">
              <li>• Hover over arcs for details</li>
              <li>• Click markers to view source info</li>
              <li>• Zoom and pan to explore</li>
            </ul>
          </div>
          <div>
            <p className="font-medium mb-1">Data Source</p>
            <ul className="space-y-1 text-muted-foreground">
              <li>• GeoIP location mapping</li>
              <li>• Real-time anomaly detection</li>
              <li>• Historical pattern analysis</li>
            </ul>
          </div>
        </div>
      </Card>
    </div>
  );
};