import React, { useState, useEffect } from 'react';
import { Card } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { ScrollArea } from '../components/ui/scroll-area';
import { 
  AlertTriangle, 
  Search, 
  Filter,
  Clock,
  MapPin,
  Eye,
  ChevronRight,
  Loader2
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';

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
    return 'SQL Injection Attempt';
  } else if (combinedText.includes('ddos') || combinedText.includes('flood')) {
    return 'DDoS Pattern Identified';
  } else if (combinedText.includes('port') || combinedText.includes('scan')) {
    return 'Port Scanning Detected';
  } else if (combinedText.includes('brute') || combinedText.includes('force')) {
    return 'Brute Force Attack';
  } else {
    return 'Suspicious Activity';
  }
};

// Helper function to determine severity
const determineSeverity = (request) => {
  const score = request.anomaly_score || 0;
  const classification = request.classification || '';
  const ruleMetadata = request.rule_metadata || {};
  
  // If anomaly_score is null or 0, default to medium severity
  if (score === null || score === 0) {
    return 'medium';
  }
  
  if (score >= 0.9 || classification === 'critical') {
    return 'critical';
  } else if (score >= 0.7 || classification === 'high') {
    return 'high';
  } else if (score >= 0.4 || classification === 'medium') {
    return 'medium';
  } else {
    return 'low';
  }
};

// Transform API response to anomaly format
const transformBlockedRequest = (request) => {
  const httpLog = request.http_log || {};
  const zeekFeatures = request.zeek_features || {};
  const ruleMetadata = request.rule_metadata || {};
  
  // Extract source IP from http_log or zeek_features
  const sourceIp = httpLog['id.orig_h'] || zeekFeatures['id.orig_h'] || 'N/A';
  
  return {
    id: request.request_id || 'N/A',
    timestamp: request.timestamp || 'N/A',
    type: inferAttackType(request),
    severity: determineSeverity(request),
    sourceIp: sourceIp,
    targetEndpoint: httpLog.uri || 'N/A',
    confidence: request.anomaly_score ? Math.round(request.anomaly_score * 100) : 50,
    status: ruleMetadata.status || 'pending_generation'
  };
};

// Fetch blocked requests from API
const fetchBlockedRequests = async () => {
  try {
    const response = await fetch(`${API_BASE_URL}/admin/requests/correlated`);
    const data = await response.json();
    return (data.requests || []).map(transformBlockedRequest);
  } catch (error) {
    console.error('Error fetching blocked requests:', error);
    return [];
  }
};

export const Anomalies = () => {
  const navigate = useNavigate();
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedSeverity, setSelectedSeverity] = useState('all');
  const [anomalies, setAnomalies] = useState([]);
  const [loading, setLoading] = useState(true);
  const [stats, setStats] = useState({
    critical: 0,
    high: 0,
    medium: 0,
    low: 0
  });

  // Fetch data on component mount
  useEffect(() => {
    const loadData = async () => {
      setLoading(true);
      const data = await fetchBlockedRequests();
      setAnomalies(data);
      
      // Calculate stats
      const newStats = {
        critical: data.filter(a => a.severity === 'critical').length,
        high: data.filter(a => a.severity === 'high').length,
        medium: data.filter(a => a.severity === 'medium').length,
        low: data.filter(a => a.severity === 'low').length
      };
      setStats(newStats);
      setLoading(false);
    };
    
    loadData();
  }, []);

  const getSeverityVariant = (severity) => {
    switch (severity) {
      case 'critical': return 'destructive';
      case 'high': return 'warning';
      case 'medium': return 'default';
      default: return 'outline';
    }
  };

  const getStatusVariant = (status) => {
    switch (status) {
      case 'active': return 'destructive';
      case 'investigating': return 'warning';
      case 'blocked': return 'default';
      case 'resolved': return 'success';
      default: return 'outline';
    }
  };

  const filteredAnomalies = anomalies.filter(anomaly => {
    const matchesSearch = anomaly.type.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         anomaly.sourceIp.includes(searchTerm) ||
                         anomaly.id.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesSeverity = selectedSeverity === 'all' || anomaly.severity === selectedSeverity;
    return matchesSearch && matchesSeverity;
  });

  return (
    <div className="space-y-6 p-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Anomalies & Alerts</h1>
        <p className="text-muted-foreground mt-1">
          Detected network anomalies and security threats
        </p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card className="p-4 border-2 border-destructive/30 bg-destructive/5">
          <div className="text-sm text-muted-foreground mb-1">Critical</div>
          <div className="text-2xl font-bold">{loading ? '...' : stats.critical}</div>
        </Card>
        <Card className="p-4 border-2 border-warning/30 bg-warning/5">
          <div className="text-sm text-muted-foreground mb-1">High</div>
          <div className="text-2xl font-bold">{loading ? '...' : stats.high}</div>
        </Card>
        <Card className="p-4 border-2 border-border">
          <div className="text-sm text-muted-foreground mb-1">Medium</div>
          <div className="text-2xl font-bold">{loading ? '...' : stats.medium}</div>
        </Card>
        <Card className="p-4 border-2 border-success/30 bg-success/5">
          <div className="text-sm text-muted-foreground mb-1">Low</div>
          <div className="text-2xl font-bold">{loading ? '...' : stats.low}</div>
        </Card>
      </div>

      {/* Filters */}
      <Card className="p-4">
        <div className="flex flex-col md:flex-row gap-4">
          <div className="flex-1 relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Search by ID, type, or IP address..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="pl-10"
            />
          </div>
          <div className="flex gap-2">
            <Button
              variant={selectedSeverity === 'all' ? 'default' : 'outline'}
              onClick={() => setSelectedSeverity('all')}
              size="sm"
            >
              All
            </Button>
            <Button
              variant={selectedSeverity === 'critical' ? 'destructive' : 'outline'}
              onClick={() => setSelectedSeverity('critical')}
              size="sm"
            >
              Critical
            </Button>
            <Button
              variant={selectedSeverity === 'high' ? 'default' : 'outline'}
              onClick={() => setSelectedSeverity('high')}
              size="sm"
            >
              High
            </Button>
            <Button
              variant={selectedSeverity === 'medium' ? 'default' : 'outline'}
              onClick={() => setSelectedSeverity('medium')}
              size="sm"
            >
              Medium
            </Button>
          </div>
        </div>
      </Card>

      {/* Anomalies List */}
      <Card className="p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold">Detected Anomalies</h3>
          <span className="text-sm text-muted-foreground">
            {loading ? 'Loading...' : `${filteredAnomalies.length} results`}
          </span>
        </div>
        <ScrollArea className="h-[600px]">
          {loading ? (
            <div className="flex items-center justify-center h-full">
              <Loader2 className="h-8 w-8 animate-spin text-primary" />
            </div>
          ) : filteredAnomalies.length === 0 ? (
            <div className="text-center py-12 text-muted-foreground">
              <AlertTriangle className="h-12 w-12 mx-auto mb-4 opacity-50" />
              <p>No anomalies found</p>
            </div>
          ) : (
          <div className="space-y-3">
            {filteredAnomalies.map((anomaly) => (
              <div
                key={anomaly.id}
                className="flex items-center gap-4 p-4 rounded-lg border border-border hover:bg-muted/50 transition-colors cursor-pointer"
                onClick={() => navigate(`/anomaly/${anomaly.id}`)}
              >
                <div className="flex-1 min-w-0 space-y-2">
                  <div className="flex items-center gap-3 flex-wrap">
                    <span className="font-mono text-sm font-medium">{anomaly.id}</span>
                    <Badge variant={getSeverityVariant(anomaly.severity)} className="text-[10px]">
                      {anomaly.severity.toUpperCase()}
                    </Badge>
                    <Badge variant={getStatusVariant(anomaly.status)} className="text-[10px]">
                      {anomaly.status.toUpperCase()}
                    </Badge>
                    <span className="text-xs text-muted-foreground flex items-center gap-1">
                      <Clock className="h-3 w-3" />
                      {anomaly.timestamp}
                    </span>
                  </div>
                  <p className="font-medium">{anomaly.type}</p>
                  <div className="flex items-center gap-4 text-xs text-muted-foreground">
                    <span className="flex items-center gap-1">
                      <MapPin className="h-3 w-3" />
                      Source: {anomaly.sourceIp}
                    </span>
                    <span>Target: {anomaly.targetEndpoint}</span>
                    <span className="font-mono">Confidence: {anomaly.confidence}%</span>
                  </div>
                </div>
                <Button variant="ghost" size="icon">
                  <ChevronRight className="h-5 w-5" />
                </Button>
              </div>
            ))}
          </div>
          )}
        </ScrollArea>
      </Card>
    </div>
  );
};