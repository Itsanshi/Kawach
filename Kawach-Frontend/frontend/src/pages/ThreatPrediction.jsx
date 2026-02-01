import React, { useState } from 'react';
import { Card } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import { Button } from '../components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { 
  TrendingUp,
  AlertTriangle,
  Calendar,
  Target,
  Activity,
  Shield,
  Zap
} from 'lucide-react';
import {
  LineChart,
  Line,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar
} from 'recharts';

const predictionData = [
  { day: 'Today', ddos: 65, recon: 45, api: 30, malware: 20 },
  { day: 'Tomorrow', ddos: 72, recon: 52, api: 38, malware: 25 },
  { day: '+2 Days', ddos: 68, recon: 48, api: 35, malware: 22 },
  { day: '+3 Days', ddos: 58, recon: 40, api: 28, malware: 18 }
];

const riskHeatmap = [
  { region: 'South Asia', risk: 85 },
  { region: 'Southeast Asia', risk: 72 },
  { region: 'Middle East', risk: 68 },
  { region: 'East Asia', risk: 55 },
  { region: 'Europe', risk: 42 },
  { region: 'Americas', risk: 35 }
];

const radarData = [
  { threat: 'DDoS', current: 65, predicted: 72, fullMark: 100 },
  { threat: 'Reconnaissance', current: 45, predicted: 52, fullMark: 100 },
  { threat: 'API Abuse', current: 30, predicted: 38, fullMark: 100 },
  { threat: 'Malware', current: 20, predicted: 25, fullMark: 100 },
  { threat: 'Brute Force', current: 35, predicted: 42, fullMark: 100 }
];

const globalEvents = [
  {
    id: 1,
    date: '2024-01-15',
    event: 'International Maritime Exercise',
    impact: 'high',
    predictedAttacks: ['DDoS', 'Reconnaissance'],
    confidence: 87
  },
  {
    id: 2,
    date: '2024-01-18',
    event: 'Naval Technology Summit',
    impact: 'medium',
    predictedAttacks: ['Phishing', 'Social Engineering'],
    confidence: 72
  },
  {
    id: 3,
    date: '2024-01-20',
    event: 'Cyber Defense Conference',
    impact: 'high',
    predictedAttacks: ['API Exploitation', 'Zero-day Attempts'],
    confidence: 91
  }
];

export const ThreatPrediction = () => {
  const [selectedTimeframe, setSelectedTimeframe] = useState('48h');

  return (
    <div className="space-y-6 p-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold tracking-tight flex items-center gap-3">
          <TrendingUp className="h-8 w-8 text-primary" />
          Threat Prediction & Global Events
        </h1>
        <p className="text-muted-foreground mt-1">
          AI-driven predictive analysis of cyber threats based on global geopolitical events
        </p>
      </div>

      {/* Prediction Overview */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card className="p-4 border-2 border-warning/30 bg-warning/5">
          <div className="flex items-center justify-between mb-2">
            <div className="text-sm text-muted-foreground">Next 24h Risk</div>
            <AlertTriangle className="h-5 w-5 text-warning" />
          </div>
          <div className="text-2xl font-bold">High</div>
          <div className="text-xs text-muted-foreground mt-1">Confidence: 87%</div>
        </Card>
        <Card className="p-4">
          <div className="flex items-center justify-between mb-2">
            <div className="text-sm text-muted-foreground">Top Threat</div>
            <Target className="h-5 w-5 text-destructive" />
          </div>
          <div className="text-lg font-bold">DDoS</div>
          <div className="text-xs text-muted-foreground mt-1">+15% predicted</div>
        </Card>
        <Card className="p-4">
          <div className="flex items-center justify-between mb-2">
            <div className="text-sm text-muted-foreground">Global Events</div>
            <Calendar className="h-5 w-5 text-primary" />
          </div>
          <div className="text-2xl font-bold">3</div>
          <div className="text-xs text-muted-foreground mt-1">Next 7 days</div>
        </Card>
        <Card className="p-4 border-2 border-primary/30 bg-primary/5">
          <div className="flex items-center justify-between mb-2">
            <div className="text-sm text-muted-foreground">Model Accuracy</div>
            <Activity className="h-5 w-5 text-primary" />
          </div>
          <div className="text-2xl font-bold">94.2%</div>
          <div className="text-xs text-muted-foreground mt-1">Last 30 days</div>
        </Card>
      </div>

      {/* Prediction Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Timeline Prediction */}
        <Card className="p-6">
          <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
            <TrendingUp className="h-5 w-5 text-primary" />
            Attack Type Prediction (Next 72h)
          </h3>
          <ResponsiveContainer width="100%" height={300}>
            <AreaChart data={predictionData}>
              <defs>
                <linearGradient id="ddosGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="hsl(var(--destructive))" stopOpacity={0.3}/>
                  <stop offset="95%" stopColor="hsl(var(--destructive))" stopOpacity={0}/>
                </linearGradient>
                <linearGradient id="reconGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="hsl(var(--warning))" stopOpacity={0.3}/>
                  <stop offset="95%" stopColor="hsl(var(--warning))" stopOpacity={0}/>
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
              <XAxis dataKey="day" stroke="hsl(var(--muted-foreground))" style={{ fontSize: '12px' }} />
              <YAxis stroke="hsl(var(--muted-foreground))" style={{ fontSize: '12px' }} />
              <Tooltip
                contentStyle={{
                  backgroundColor: 'hsl(var(--popover))',
                  border: '1px solid hsl(var(--border))',
                  borderRadius: '6px'
                }}
              />
              <Area type="monotone" dataKey="ddos" stroke="hsl(var(--destructive))" fill="url(#ddosGradient)" name="DDoS" />
              <Area type="monotone" dataKey="recon" stroke="hsl(var(--warning))" fill="url(#reconGradient)" name="Reconnaissance" />
            </AreaChart>
          </ResponsiveContainer>
        </Card>

        {/* Threat Radar */}
        <Card className="p-6">
          <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
            <Target className="h-5 w-5 text-primary" />
            Current vs Predicted Threat Levels
          </h3>
          <ResponsiveContainer width="100%" height={300}>
            <RadarChart data={radarData}>
              <PolarGrid stroke="hsl(var(--border))" />
              <PolarAngleAxis dataKey="threat" stroke="hsl(var(--muted-foreground))" style={{ fontSize: '11px' }} />
              <PolarRadiusAxis stroke="hsl(var(--muted-foreground))" />
              <Radar name="Current" dataKey="current" stroke="hsl(var(--primary))" fill="hsl(var(--primary))" fillOpacity={0.3} />
              <Radar name="Predicted" dataKey="predicted" stroke="hsl(var(--destructive))" fill="hsl(var(--destructive))" fillOpacity={0.3} />
              <Tooltip
                contentStyle={{
                  backgroundColor: 'hsl(var(--popover))',
                  border: '1px solid hsl(var(--border))',
                  borderRadius: '6px'
                }}
              />
            </RadarChart>
          </ResponsiveContainer>
        </Card>
      </div>

      {/* Global Events Timeline */}
      <Card className="p-6">
        <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
          <Calendar className="h-5 w-5 text-primary" />
          Upcoming Global Events & Predicted Impact
        </h3>
        <div className="space-y-4">
          {globalEvents.map((event) => (
            <div key={event.id} className="p-4 rounded-lg border border-border hover:bg-muted/50 transition-colors">
              <div className="flex items-start justify-between mb-3">
                <div className="flex-1">
                  <div className="flex items-center gap-3 mb-2">
                    <Badge variant={event.impact === 'high' ? 'destructive' : 'default'} className="text-[10px]">
                      {event.impact.toUpperCase()} IMPACT
                    </Badge>
                    <span className="text-xs text-muted-foreground">{event.date}</span>
                  </div>
                  <h4 className="font-semibold mb-2">{event.event}</h4>
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="text-sm text-muted-foreground">Predicted Attacks:</span>
                    {event.predictedAttacks.map((attack, idx) => (
                      <Badge key={idx} variant="outline" className="text-[10px]">
                        {attack}
                      </Badge>
                    ))}
                  </div>
                </div>
                <div className="text-right">
                  <div className="text-xs text-muted-foreground mb-1">Confidence</div>
                  <div className="text-xl font-bold font-mono">{event.confidence}%</div>
                </div>
              </div>
            </div>
          ))}
        </div>
      </Card>

      {/* Region-wise Risk Heatmap */}
      <Card className="p-6">
        <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
          <Shield className="h-5 w-5 text-primary" />
          Regional Risk Assessment (Next 48h)
        </h3>
        <div className="space-y-3">
          {riskHeatmap.map((item, index) => (
            <div key={index} className="flex items-center gap-4">
              <div className="w-32 text-sm font-medium">{item.region}</div>
              <div className="flex-1 h-8 bg-muted rounded-full overflow-hidden relative">
                <div
                  className={`h-full transition-all duration-500 ${
                    item.risk >= 80 ? 'bg-destructive' :
                    item.risk >= 60 ? 'bg-warning' :
                    item.risk >= 40 ? 'bg-primary' : 'bg-success'
                  }`}
                  style={{ width: `${item.risk}%` }}
                />
                <span className="absolute inset-0 flex items-center justify-center text-xs font-bold">
                  {item.risk}%
                </span>
              </div>
              <Badge
                variant={item.risk >= 80 ? 'destructive' : item.risk >= 60 ? 'warning' : 'default'}
                className="w-20 justify-center"
              >
                {item.risk >= 80 ? 'HIGH' : item.risk >= 60 ? 'ELEVATED' : 'MODERATE'}
              </Badge>
            </div>
          ))}
        </div>
      </Card>

      {/* 48-Hour Outlook */}
      <Card className="p-6 border-2 border-primary/30">
        <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
          <Zap className="h-5 w-5 text-primary" />
          Next 48-Hour Threat Outlook
        </h3>
        <div className="space-y-3 text-sm">
          <div className="flex gap-3">
            <div className="w-8 h-8 rounded-full bg-destructive/10 flex items-center justify-center flex-shrink-0">
              <span className="text-destructive font-bold">1</span>
            </div>
            <div>
              <p className="font-medium mb-1">Elevated DDoS Risk</p>
              <p className="text-muted-foreground">
                International maritime exercise likely to trigger coordinated DDoS attempts. Recommend increased WAF capacity and rate limiting.
              </p>
            </div>
          </div>
          <div className="flex gap-3">
            <div className="w-8 h-8 rounded-full bg-warning/10 flex items-center justify-center flex-shrink-0">
              <span className="text-warning font-bold">2</span>
            </div>
            <div>
              <p className="font-medium mb-1">Increased Reconnaissance Activity</p>
              <p className="text-muted-foreground">
                Network scanning and port discovery attempts expected to rise by 52%. Enhanced monitoring of perimeter systems advised.
              </p>
            </div>
          </div>
          <div className="flex gap-3">
            <div className="w-8 h-8 rounded-full bg-primary/10 flex items-center justify-center flex-shrink-0">
              <span className="text-primary font-bold">3</span>
            </div>
            <div>
              <p className="font-medium mb-1">API Exploitation Attempts</p>
              <p className="text-muted-foreground">
                Predicted 38% increase in API abuse patterns. Review authentication mechanisms and implement additional rate limiting on sensitive endpoints.
              </p>
            </div>
          </div>
        </div>
      </Card>
    </div>
  );
};