import React, { useState } from 'react';
import { Card } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { ScrollArea } from '../components/ui/scroll-area';
import { 
  Brain,
  Sparkles,
  Target,
  TrendingUp,
  Network,
  Lightbulb,
  Activity,
  Shield
} from 'lucide-react';
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  ScatterChart,
  Scatter,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ZAxis
} from 'recharts';

// Mock data for clustering
const clusterData = [
  { x: 45, y: 75, z: 80, cluster: 'SQL Injection', count: 23 },
  { x: 62, y: 45, z: 60, cluster: 'SQL Injection', count: 18 },
  { x: 38, y: 82, z: 70, cluster: 'SQL Injection', count: 15 },
  { x: 75, y: 35, z: 90, cluster: 'DDoS', count: 31 },
  { x: 82, y: 42, z: 85, cluster: 'DDoS', count: 27 },
  { x: 68, y: 28, z: 88, cluster: 'DDoS', count: 22 },
  { x: 25, y: 55, z: 45, cluster: 'XSS', count: 12 },
  { x: 32, y: 48, z: 50, cluster: 'XSS', count: 9 },
  { x: 18, y: 62, z: 42, cluster: 'XSS', count: 8 }
];

const confidenceEvolution = [
  { week: 'W1', confidence: 78, accuracy: 82 },
  { week: 'W2', confidence: 82, accuracy: 85 },
  { week: 'W3', confidence: 85, accuracy: 89 },
  { week: 'W4', confidence: 89, accuracy: 92 },
  { week: 'W5', confidence: 92, accuracy: 94 },
  { week: 'W6', confidence: 94, accuracy: 96 }
];

const reasoningSteps = [
  {
    step: 1,
    title: 'Pattern Recognition',
    description: 'Identified unusual SQL query patterns in request payload',
    confidence: 97,
    evidence: ['Quote escaping detected', 'Comment sequence found', 'OR logic bypass attempt']
  },
  {
    step: 2,
    title: 'Behavioral Analysis',
    description: 'Source IP shows automated tool signatures',
    confidence: 89,
    evidence: ['Request rate exceeds human threshold', 'No browser fingerprint', 'Direct API calls']
  },
  {
    step: 3,
    title: 'Historical Correlation',
    description: 'Similar patterns seen in 23 previous attacks',
    confidence: 94,
    evidence: ['Matches known attack campaigns', '87% similarity to ANO-2024-1532', 'Same threat actor TTPs']
  },
  {
    step: 4,
    title: 'Risk Assessment',
    description: 'Target endpoint has critical data access',
    confidence: 92,
    evidence: ['Database connection endpoint', 'No input sanitization', 'Admin privileges possible']
  }
];

export const AICapabilities = () => {
  const [selectedCluster, setSelectedCluster] = useState(null);

  return (
    <div className="space-y-6 p-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold tracking-tight flex items-center gap-3">
          <Brain className="h-8 w-8 text-primary" />
          AI Reasoning & Capabilities
        </h1>
        <p className="text-muted-foreground mt-1">
          Transparent AI decision-making, self-learning patterns, and intelligent threat understanding
        </p>
      </div>

      {/* Capability Overview */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card className="p-4 border-2 border-primary/30 bg-primary/5">
          <div className="flex items-center gap-3 mb-2">
            <Sparkles className="h-5 w-5 text-primary" />
            <div className="text-sm text-muted-foreground">AI Confidence</div>
          </div>
          <div className="text-2xl font-bold">96.8%</div>
        </Card>
        <Card className="p-4">
          <div className="flex items-center gap-3 mb-2">
            <Target className="h-5 w-5 text-success" />
            <div className="text-sm text-muted-foreground">Patterns Learned</div>
          </div>
          <div className="text-2xl font-bold">1,247</div>
        </Card>
        <Card className="p-4">
          <div className="flex items-center gap-3 mb-2">
            <Network className="h-5 w-5 text-warning" />
            <div className="text-sm text-muted-foreground">Attack Clusters</div>
          </div>
          <div className="text-2xl font-bold">8</div>
        </Card>
        <Card className="p-4">
          <div className="flex items-center gap-3 mb-2">
            <TrendingUp className="h-5 w-5 text-primary" />
            <div className="text-sm text-muted-foreground">Accuracy Gain</div>
          </div>
          <div className="text-2xl font-bold">+18%</div>
        </Card>
      </div>

      <Tabs defaultValue="reasoning" className="space-y-6">
        <TabsList>
          <TabsTrigger value="reasoning">
            <Lightbulb className="h-4 w-4 mr-2" />
            AI Reasoning
          </TabsTrigger>
          <TabsTrigger value="clustering">
            <Network className="h-4 w-4 mr-2" />
            Pattern Clustering
          </TabsTrigger>
          <TabsTrigger value="learning">
            <TrendingUp className="h-4 w-4 mr-2" />
            Self-Learning
          </TabsTrigger>
          <TabsTrigger value="simulation">
            <Activity className="h-4 w-4 mr-2" />
            What-If Scenarios
          </TabsTrigger>
        </TabsList>

        {/* AI Reasoning Tab */}
        <TabsContent value="reasoning" className="space-y-4">
          <Card className="p-6">
            <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <Brain className="h-5 w-5 text-primary" />
              How AI Detected This Threat
            </h3>
            <p className="text-sm text-muted-foreground mb-6">
              Example: SQL Injection Attack (ANO-2024-1547) - Step-by-step reasoning process
            </p>
            <div className="space-y-4">
              {reasoningSteps.map((step) => (
                <div key={step.step} className="relative">
                  <div className="flex gap-4">
                    <div className="flex flex-col items-center">
                      <div className="w-10 h-10 rounded-full bg-primary/10 border-2 border-primary flex items-center justify-center font-bold text-primary">
                        {step.step}
                      </div>
                      {step.step < reasoningSteps.length && (
                        <div className="w-0.5 h-full bg-border my-2" />
                      )}
                    </div>
                    <div className="flex-1 pb-6">
                      <div className="flex items-center gap-3 mb-2">
                        <h4 className="font-semibold">{step.title}</h4>
                        <Badge variant="outline" className="font-mono text-[10px]">
                          {step.confidence}% Confidence
                        </Badge>
                      </div>
                      <p className="text-sm text-muted-foreground mb-3">{step.description}</p>
                      <div className="space-y-1">
                        <p className="text-xs text-muted-foreground font-medium">Evidence:</p>
                        {step.evidence.map((evidence, idx) => (
                          <div key={idx} className="flex items-start gap-2 text-xs">
                            <span className="text-primary mt-0.5">•</span>
                            <span>{evidence}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </Card>

          {/* Natural Language Summary */}
          <Card className="p-6 border-2 border-primary/30">
            <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <Sparkles className="h-5 w-5 text-primary" />
              AI-Generated Summary
            </h3>
            <div className="space-y-3 text-sm">
              <p className="leading-relaxed">
                <span className="font-semibold">Today's Threat Landscape:</span> KAWACH detected and blocked 43 malicious requests across 8 distinct attack patterns. The primary threat vector was SQL injection attempts (52%), followed by DDoS patterns (23%) and XSS exploits (18%).
              </p>
              <p className="leading-relaxed">
                <span className="font-semibold">Key Insight:</span> Source IP 203.45.67.89 exhibited automated attack tool behavior with 97% confidence. The attack signature matches a known APT group's tactics, techniques, and procedures (TTPs) documented in 23 previous incidents.
              </p>
              <p className="leading-relaxed">
                <span className="font-semibold">Recommended Action:</span> The ML model suggests implementing stricter rate limiting on /api/users/login endpoint and adding parameterized query validation. This would reduce similar attack success probability by approximately 89%.
              </p>
            </div>
          </Card>
        </TabsContent>

        {/* Pattern Clustering Tab */}
        <TabsContent value="clustering" className="space-y-4">
          <Card className="p-6">
            <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <Network className="h-5 w-5 text-primary" />
              Attack Pattern Clustering
            </h3>
            <p className="text-sm text-muted-foreground mb-6">
              AI automatically groups similar attack patterns to identify campaigns and threat actors
            </p>
            <ResponsiveContainer width="100%" height={400}>
              <ScatterChart>
                <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                <XAxis 
                  dataKey="x" 
                  name="Similarity" 
                  stroke="hsl(var(--muted-foreground))"
                  label={{ value: 'Attack Signature Similarity', position: 'bottom' }}
                />
                <YAxis 
                  dataKey="y" 
                  name="Frequency" 
                  stroke="hsl(var(--muted-foreground))"
                  label={{ value: 'Occurrence Frequency', angle: -90, position: 'left' }}
                />
                <ZAxis dataKey="z" range={[100, 1000]} />
                <Tooltip 
                  cursor={{ strokeDasharray: '3 3' }}
                  contentStyle={{ 
                    backgroundColor: 'hsl(var(--popover))',
                    border: '1px solid hsl(var(--border))',
                    borderRadius: '6px'
                  }}
                />
                <Scatter 
                  name="SQL Injection" 
                  data={clusterData.filter(d => d.cluster === 'SQL Injection')} 
                  fill="hsl(var(--destructive))"
                  opacity={0.6}
                />
                <Scatter 
                  name="DDoS" 
                  data={clusterData.filter(d => d.cluster === 'DDoS')} 
                  fill="hsl(var(--warning))"
                  opacity={0.6}
                />
                <Scatter 
                  name="XSS" 
                  data={clusterData.filter(d => d.cluster === 'XSS')} 
                  fill="hsl(var(--primary))"
                  opacity={0.6}
                />
              </ScatterChart>
            </ResponsiveContainer>
          </Card>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {['SQL Injection', 'DDoS', 'XSS'].map((cluster, idx) => (
              <Card key={idx} className="p-4">
                <h4 className="font-semibold mb-3">{cluster} Cluster</h4>
                <div className="space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Total Instances:</span>
                    <span className="font-mono font-bold">{clusterData.filter(d => d.cluster === cluster).reduce((sum, d) => sum + d.count, 0)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Avg. Confidence:</span>
                    <span className="font-mono font-bold">92%</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Distinct Sources:</span>
                    <span className="font-mono font-bold">{Math.floor(Math.random() * 20 + 10)}</span>
                  </div>
                </div>
              </Card>
            ))}
          </div>
        </TabsContent>

        {/* Self-Learning Tab */}
        <TabsContent value="learning" className="space-y-4">
          <Card className="p-6">
            <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <TrendingUp className="h-5 w-5 text-primary" />
              Model Confidence Evolution
            </h3>
            <p className="text-sm text-muted-foreground mb-6">
              Watch how KAWACH's AI improves accuracy over time through continuous learning
            </p>
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={confidenceEvolution}>
                <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                <XAxis dataKey="week" stroke="hsl(var(--muted-foreground))" />
                <YAxis stroke="hsl(var(--muted-foreground))" domain={[70, 100]} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: 'hsl(var(--popover))',
                    border: '1px solid hsl(var(--border))',
                    borderRadius: '6px'
                  }}
                />
                <Line 
                  type="monotone" 
                  dataKey="confidence" 
                  stroke="hsl(var(--primary))" 
                  strokeWidth={3}
                  name="Model Confidence"
                  dot={{ fill: 'hsl(var(--primary))' }}
                />
                <Line 
                  type="monotone" 
                  dataKey="accuracy" 
                  stroke="hsl(var(--success))" 
                  strokeWidth={3}
                  name="Detection Accuracy"
                  dot={{ fill: 'hsl(var(--success))' }}
                />
              </LineChart>
            </ResponsiveContainer>
          </Card>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <Card className="p-6">
              <h4 className="font-semibold mb-4">Baseline Adaptation</h4>
              <div className="space-y-3 text-sm">
                <p className="text-muted-foreground">
                  AI continuously adapts to normal network behavior changes:
                </p>
                <div className="space-y-2">
                  <div className="flex items-center gap-2">
                    <div className="w-2 h-2 rounded-full bg-success" />
                    <span>Traffic pattern shifts detected and learned</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <div className="w-2 h-2 rounded-full bg-success" />
                    <span>New legitimate endpoints automatically whitelisted</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <div className="w-2 h-2 rounded-full bg-success" />
                    <span>Seasonal variations incorporated into baseline</span>
                  </div>
                </div>
              </div>
            </Card>

            <Card className="p-6">
              <h4 className="font-semibold mb-4">Feedback Loop Integration</h4>
              <div className="space-y-3 text-sm">
                <p className="text-muted-foreground">
                  Human feedback improves AI decision-making:
                </p>
                <div className="space-y-2">
                  <div className="flex justify-between">
                    <span>False positives marked:</span>
                    <span className="font-mono font-bold">23</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Rules approved:</span>
                    <span className="font-mono font-bold">18</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Model retraining cycles:</span>
                    <span className="font-mono font-bold">6</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Accuracy improvement:</span>
                    <span className="font-mono font-bold text-success">+18%</span>
                  </div>
                </div>
              </div>
            </Card>
          </div>
        </TabsContent>

        {/* What-If Scenarios Tab */}
        <TabsContent value="simulation" className="space-y-4">
          <Card className="p-6">
            <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <Activity className="h-5 w-5 text-primary" />
              What-If Scenario Simulations
            </h3>
            <p className="text-sm text-muted-foreground mb-6">
              Test different security configurations and predict their effectiveness
            </p>
            <div className="space-y-4">
              <div className="p-4 rounded-lg border-2 border-primary/30 bg-primary/5">
                <h4 className="font-semibold mb-2 flex items-center gap-2">
                  <Shield className="h-4 w-4 text-primary" />
                  Scenario 1: Increase Rate Limiting by 50%
                </h4>
                <div className="grid grid-cols-2 gap-4 mt-3 text-sm">
                  <div>
                    <span className="text-muted-foreground">Predicted Block Rate:</span>
                    <div className="text-lg font-bold text-success">+32%</div>
                  </div>
                  <div>
                    <span className="text-muted-foreground">False Positive Impact:</span>
                    <div className="text-lg font-bold text-warning">+5%</div>
                  </div>
                </div>
              </div>

              <div className="p-4 rounded-lg border border-border">
                <h4 className="font-semibold mb-2">Scenario 2: Lower ML Confidence Threshold to 75%</h4>
                <div className="grid grid-cols-2 gap-4 mt-3 text-sm">
                  <div>
                    <span className="text-muted-foreground">Detection Coverage:</span>
                    <div className="text-lg font-bold text-success">+15%</div>
                  </div>
                  <div>
                    <span className="text-muted-foreground">Alert Volume:</span>
                    <div className="text-lg font-bold text-destructive">+45%</div>
                  </div>
                </div>
              </div>

              <div className="p-4 rounded-lg border border-border">
                <h4 className="font-semibold mb-2">Scenario 3: Enable Geographic Blocking for High-Risk Regions</h4>
                <div className="grid grid-cols-2 gap-4 mt-3 text-sm">
                  <div>
                    <span className="text-muted-foreground">Threat Reduction:</span>
                    <div className="text-lg font-bold text-success">-28%</div>
                  </div>
                  <div>
                    <span className="text-muted-foreground">Legitimate Traffic Impact:</span>
                    <div className="text-lg font-bold">-2%</div>
                  </div>
                </div>
              </div>
            </div>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
};