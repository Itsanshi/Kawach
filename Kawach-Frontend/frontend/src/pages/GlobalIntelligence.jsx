import React, { useState } from 'react';
import { Card } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { ScrollArea } from '../components/ui/scroll-area';
import { 
  Globe,
  TrendingUp,
  Search,
  AlertCircle,
  ExternalLink,
  Filter,
  MapPin,
  Clock
} from 'lucide-react';

const mockGlobalIncidents = [
  {
    id: 1,
    region: 'Southeast Asia',
    country: 'Singapore',
    attackType: 'SQL Injection Campaign',
    severity: 'high',
    timestamp: '2024-01-15 14:45:00',
    similarity: 94,
    description: 'Large-scale SQL injection attempts targeting financial sector',
    correlatedTo: 'ANO-2024-1547',
    source: 'APAC Threat Intelligence Network'
  },
  {
    id: 2,
    region: 'Middle East',
    country: 'UAE',
    attackType: 'DDoS Attack Pattern',
    severity: 'critical',
    timestamp: '2024-01-15 13:20:00',
    similarity: 87,
    description: 'Coordinated DDoS attacks on government infrastructure',
    correlatedTo: 'ANO-2024-1543',
    source: 'Global Cyber Defense Alliance'
  },
  {
    id: 3,
    region: 'East Asia',
    country: 'Japan',
    attackType: 'Port Scanning Activity',
    severity: 'medium',
    timestamp: '2024-01-15 12:10:00',
    similarity: 76,
    description: 'Systematic port scanning across maritime communication systems',
    correlatedTo: null,
    source: 'Asia-Pacific CERT'
  },
  {
    id: 4,
    region: 'Europe',
    country: 'UK',
    attackType: 'API Abuse Detection',
    severity: 'high',
    timestamp: '2024-01-15 11:30:00',
    similarity: 82,
    description: 'Automated API exploitation attempts on defense systems',
    correlatedTo: 'ANO-2024-1546',
    source: 'NATO Cyber Defence Centre'
  },
  {
    id: 5,
    region: 'North America',
    country: 'USA',
    attackType: 'Brute Force Attempts',
    severity: 'high',
    timestamp: '2024-01-15 10:15:00',
    similarity: 91,
    description: 'Credential stuffing attacks on military login portals',
    correlatedTo: 'ANO-2024-1542',
    source: 'US-CERT'
  },
  {
    id: 6,
    region: 'South Asia',
    country: 'India',
    attackType: 'XSS Exploitation',
    severity: 'medium',
    timestamp: '2024-01-15 09:45:00',
    similarity: 68,
    description: 'Cross-site scripting attempts on government web applications',
    correlatedTo: 'ANO-2024-1544',
    source: 'CERT-In'
  }
];

export const GlobalIntelligence = () => {
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedSeverity, setSelectedSeverity] = useState('all');

  const filteredIncidents = mockGlobalIncidents.filter(incident => {
    const matchesSearch = incident.attackType.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         incident.country.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         incident.region.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesSeverity = selectedSeverity === 'all' || incident.severity === selectedSeverity;
    return matchesSearch && matchesSeverity;
  });

  const getSeverityVariant = (severity) => {
    switch (severity) {
      case 'critical': return 'destructive';
      case 'high': return 'warning';
      case 'medium': return 'default';
      default: return 'outline';
    }
  };

  const getSimilarityColor = (similarity) => {
    if (similarity >= 90) return 'text-destructive';
    if (similarity >= 80) return 'text-warning';
    if (similarity >= 70) return 'text-primary';
    return 'text-muted-foreground';
  };

  return (
    <div className="space-y-6 p-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold tracking-tight flex items-center gap-3">
          <Globe className="h-8 w-8 text-primary" />
          Global Intelligence Feed
        </h1>
        <p className="text-muted-foreground mt-1">
          Real-time cybersecurity incidents from partner networks and threat intelligence sources
        </p>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card className="p-4">
          <div className="text-sm text-muted-foreground mb-1">Total Incidents (24h)</div>
          <div className="text-2xl font-bold">156</div>
        </Card>
        <Card className="p-4 border-2 border-destructive/30 bg-destructive/5">
          <div className="text-sm text-muted-foreground mb-1">High Similarity</div>
          <div className="text-2xl font-bold text-destructive">12</div>
        </Card>
        <Card className="p-4 border-2 border-primary/30 bg-primary/5">
          <div className="text-sm text-muted-foreground mb-1">Correlated</div>
          <div className="text-2xl font-bold text-primary">5</div>
        </Card>
        <Card className="p-4">
          <div className="text-sm text-muted-foreground mb-1">Active Regions</div>
          <div className="text-2xl font-bold">8</div>
        </Card>
      </div>

      {/* Filters */}
      <Card className="p-4">
        <div className="flex flex-col md:flex-row gap-4">
          <div className="flex-1 relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Search by attack type, country, or region..."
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

      {/* Intelligence Feed */}
      <Card className="p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold">Global Incidents Feed</h3>
          <span className="text-sm text-muted-foreground">
            {filteredIncidents.length} incidents
          </span>
        </div>
        <ScrollArea className="h-[600px]">
          <div className="space-y-3">
            {filteredIncidents.map((incident) => (
              <div
                key={incident.id}
                className="p-4 rounded-lg border border-border hover:bg-muted/50 transition-colors"
              >
                <div className="flex items-start justify-between mb-3">
                  <div className="flex-1">
                    <div className="flex items-center gap-3 flex-wrap mb-2">
                      <h4 className="font-semibold">{incident.attackType}</h4>
                      <Badge variant={getSeverityVariant(incident.severity)} className="text-[10px]">
                        {incident.severity.toUpperCase()}
                      </Badge>
                      {incident.correlatedTo && (
                        <Badge variant="outline" className="text-[10px] border-primary text-primary">
                          CORRELATED
                        </Badge>
                      )}
                    </div>
                    <div className="flex items-center gap-4 text-xs text-muted-foreground mb-2">
                      <span className="flex items-center gap-1">
                        <MapPin className="h-3 w-3" />
                        {incident.region} · {incident.country}
                      </span>
                      <span className="flex items-center gap-1">
                        <Clock className="h-3 w-3" />
                        {incident.timestamp}
                      </span>
                    </div>
                    <p className="text-sm text-muted-foreground mb-3">{incident.description}</p>
                    <div className="flex items-center gap-4">
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-muted-foreground">Similarity Score:</span>
                        <span className={`text-sm font-bold font-mono ${getSimilarityColor(incident.similarity)}`}>
                          {incident.similarity}%
                        </span>
                        <div className="w-24 h-1.5 bg-muted rounded-full overflow-hidden">
                          <div 
                            className={`h-full ${
                              incident.similarity >= 90 ? 'bg-destructive' :
                              incident.similarity >= 80 ? 'bg-warning' :
                              incident.similarity >= 70 ? 'bg-primary' : 'bg-muted-foreground'
                            }`}
                            style={{ width: `${incident.similarity}%` }}
                          />
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
                <div className="flex items-center justify-between pt-3 border-t border-border">
                  <div className="flex items-center gap-2 text-xs text-muted-foreground">
                    <ExternalLink className="h-3 w-3" />
                    <span>Source: {incident.source}</span>
                  </div>
                  {incident.correlatedTo && (
                    <Button variant="outline" size="sm" className="h-7 text-xs">
                      View Local Anomaly: {incident.correlatedTo}
                    </Button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </ScrollArea>
      </Card>

      {/* Regional Distribution */}
      <Card className="p-6">
        <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
          <TrendingUp className="h-5 w-5 text-primary" />
          Regional Incident Distribution
        </h3>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {[
            { region: 'Asia-Pacific', count: 45, trend: '+12%' },
            { region: 'Middle East', count: 38, trend: '+8%' },
            { region: 'Europe', count: 42, trend: '-5%' },
            { region: 'Americas', count: 31, trend: '+3%' }
          ].map((item, index) => (
            <div key={index} className="p-4 rounded-lg border border-border">
              <div className="text-sm text-muted-foreground mb-1">{item.region}</div>
              <div className="text-2xl font-bold mb-1">{item.count}</div>
              <div className={`text-xs font-medium ${
                item.trend.startsWith('+') ? 'text-destructive' : 'text-success'
              }`}>
                {item.trend} from last week
              </div>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
};