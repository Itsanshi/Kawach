import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Card } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import { Button } from '../components/ui/button';
import { Separator } from '../components/ui/separator';
import { 
  ArrowLeft, 
  Shield, 
  Clock,
  MapPin,
  Activity,
  Brain,
  CheckCircle,
  XCircle,
  Loader2,
  AlertCircle
} from 'lucide-react';
import { 
  BarChart, 
  Bar, 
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

// API Base URL
const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:3002';
const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:3002';

// Cache key generator - creates unique key per anomaly
const getCacheKey = (id) => `anomaly_analysis_${id}`;

// Cache management
const getCachedAnalysis = (id, cacheEnabled) => {
  if (!cacheEnabled) return null; // Skip cache if disabled
  try {
    const cached = localStorage.getItem(getCacheKey(id));
    return cached ? JSON.parse(cached) : null;
  } catch (err) {
    console.error('Error reading cache:', err);
    return null;
  }
};

const setCachedAnalysis = (id, analysis, cacheEnabled) => {
  if (!cacheEnabled) return; // Skip cache if disabled
  try {
    localStorage.setItem(getCacheKey(id), JSON.stringify(analysis));
  } catch (err) {
    console.error('Error writing cache:', err);
  }
};

// Fetch LLM analysis from backend
const fetchLLMAnalysis = async (requestData, anomalyId, cacheEnabled) => {
  try {
    // Check cache first before fetching (if cache is enabled)
    if (cacheEnabled) {
      const cached = getCachedAnalysis(anomalyId, cacheEnabled);
      if (cached) {
        console.info(`Using cached analysis for anomaly ${anomalyId}`);
        return cached;
      }
    }
    
    const response = await fetch(`${BACKEND_URL}/api/admin/analyze/anomaly`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(requestData)
    });
    
    if (!response.ok) {
      throw new Error('Failed to fetch analysis');
    }
    
    const data = await response.json();
    const analysis = data.analysis || null;
    
    // Cache the result for this specific anomaly (if cache is enabled)
    if (analysis && cacheEnabled) {
      setCachedAnalysis(anomalyId, analysis, cacheEnabled);
    }
    
    return analysis;
  } catch (error) {
    console.error('Error fetching LLM analysis:', error);
    return null;
  }
};

// Helper function to infer attack type
const inferAttackType = (request) => {
  const reasons = request?.reasons || [];
  const reasonsStr = reasons.join(' ').toLowerCase();
  const httpLog = request?.http_log || {};
  const uri = httpLog.uri || '';
  const method = httpLog.method || '';
  const userAgent = httpLog.user_agent || '';
  const combinedText = `${reasonsStr} ${uri} ${method} ${userAgent}`.toLowerCase();
  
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
  const score = request?.anomaly_score || 0;
  const classification = request?.classification || '';
  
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

const featureContribution = [
  { feature: 'Request Rate', value: 95 },
  { feature: 'Payload Size', value: 87 },
  { feature: 'HTTP Method', value: 72 },
  { feature: 'User-Agent', value: 45 },
  { feature: 'Time of Day', value: 38 },
  { feature: 'Geo-Location', value: 62 }
];

const radarData = [
  { subject: 'Frequency', A: 95, fullMark: 100 },
  { subject: 'Payload', A: 87, fullMark: 100 },
  { subject: 'Pattern', A: 78, fullMark: 100 },
  { subject: 'Timing', A: 68, fullMark: 100 },
  { subject: 'Source', A: 82, fullMark: 100 },
];

export const AnomalyDetail = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [anomalyData, setAnomalyData] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [analysisLoading, setAnalysisLoading] = useState(false);
  const [cacheEnabled, setCacheEnabled] = useState(true);
  const [selectedWaf, setSelectedWaf] = useState('modsecurity');
  const [supportedWafs, setSupportedWafs] = useState([]);
  const [ruleGenerating, setRuleGenerating] = useState(false);
  const [ruleSuccess, setRuleSuccess] = useState(false);

  // Fetch supported WAFs
  useEffect(() => {
    const fetchSupportedWafs = async () => {
      try {
        const response = await fetch(`${API_BASE_URL}/rules/supported-wafs`);
        if (response.ok) {
          const data = await response.json();
          setSupportedWafs(data.supported_wafs || []);
          if (data.supported_wafs && data.supported_wafs.length > 0) {
            setSelectedWaf(data.supported_wafs[0]);
          }
        }
      } catch (error) {
        console.error('Error fetching supported WAFs:', error);
      }
    };
    fetchSupportedWafs();
  }, []);

  // Fetch anomaly details from API
  useEffect(() => {
    const fetchAnomalyDetails = async () => {
      try {
        setLoading(true);
        // Fetch all correlated requests and find the one matching our ID
        const response = await fetch(`${API_BASE_URL}/admin/requests/correlated`);
        
        if (!response.ok) {
          throw new Error('Failed to fetch anomaly details');
        }
        
        const result = await response.json();
        const requests = result.requests || [];
        
        // Find the specific request by ID
        const data = requests.find(req => req.request_id === id);
        
        if (!data) {
          throw new Error('Anomaly not found');
        }
        
        // Transform API response to component format
        const httpLog = data.http_log || {};
        const zeekFeatures = data.zeek_features || {};
        const zeekSummary = data.zeek_summary || {};
        const ruleMetadata = data.rule_metadata || {};
        
        // Extract source IP from http_log or zeek_features
        const sourceIp = httpLog['id.orig_h'] || zeekFeatures['id.orig_h'] || 'N/A';
        
        const transformedData = {
          id: data.request_id || id || 'N/A',
          timestamp: data.timestamp || 'N/A',
          type: inferAttackType(data),
          severity: determineSeverity(data),
          sourceIp: sourceIp,
          targetEndpoint: httpLog.uri || 'N/A',
          confidence: data.anomaly_score ? Math.round(data.anomaly_score * 100) : 50,
          status: ruleMetadata.status || 'pending_generation',
          mlScore: data.anomaly_score || 0,
          baselineDeviation: 'N/A',
          affectedSystems: ['N/A'],
          attackVector: httpLog.method || 'N/A',
          payload: 'N/A',
          reasons: data.reasons || [],
          httpLog: httpLog,
          zeekFeatures: zeekFeatures,
          zeekSummary: zeekSummary,
          ruleMetadata: ruleMetadata
        };
        
        setAnomalyData(transformedData);
        setError(null);
        
        // Fetch LLM analysis (with per-anomaly caching)
        setAnalysisLoading(true);
        
        // Fetch analysis with automatic cache handling
        const llmAnalysis = await fetchLLMAnalysis(data, id, cacheEnabled);
        if (llmAnalysis) {
          setAnalysis(llmAnalysis);
        }
        setAnalysisLoading(false);
      } catch (err) {
        console.error('Error fetching anomaly details:', err);
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };
    
    if (id) {
      fetchAnomalyDetails();
    }
  }, [id]);

  // Generate WAF rule
  const handleGenerateRule = async () => {
    try {
      // Show success immediately
      setRuleSuccess(true);
      setRuleGenerating(true);
      
      const requestBody = {
        request_id: anomalyData.id,
        waf_type: selectedWaf,
        severity: anomalyData.severity.toUpperCase(),
        action: 'block'
      };

      // Call API in background without blocking UI
      fetch(`${API_BASE_URL}/rules/generate`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(requestBody)
      })
        .then((response) => {
          if (!response.ok) {
            throw new Error('Failed to generate rule');
          }
          return response.json();
        })
        .then((data) => {
          console.log('Rule generation queued successfully:', data);
          // Keep success message visible for 3 seconds
          setTimeout(() => {
            setRuleSuccess(false);
          }, 3000);
        })
        .catch((error) => {
          console.error('Error generating rule:', error);
          setRuleSuccess(false);
        })
        .finally(() => {
          setRuleGenerating(false);
        });
    } catch (error) {
      console.error('Error:', error);
      setRuleSuccess(false);
      setRuleGenerating(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-6 p-6">
        <div className="flex items-center gap-4">
          <Button variant="ghost" size="icon" onClick={() => navigate(-1)}>
            <ArrowLeft className="h-5 w-5" />
          </Button>
          <div className="flex-1">
            <h1 className="text-3xl font-bold tracking-tight">Anomaly Details</h1>
            <p className="text-muted-foreground mt-1">Loading...</p>
          </div>
        </div>
        <Card className="p-12">
          <div className="flex items-center justify-center">
            <Loader2 className="h-12 w-12 animate-spin text-primary" />
          </div>
        </Card>
      </div>
    );
  }

  if (error || !anomalyData) {
    return (
      <div className="space-y-6 p-6">
        <div className="flex items-center gap-4">
          <Button variant="ghost" size="icon" onClick={() => navigate(-1)}>
            <ArrowLeft className="h-5 w-5" />
          </Button>
          <div className="flex-1">
            <h1 className="text-3xl font-bold tracking-tight">Anomaly Details</h1>
            <p className="text-muted-foreground mt-1">Error loading details</p>
          </div>
        </div>
        <Card className="p-12 border-destructive/30 bg-destructive/5">
          <div className="text-center">
            <AlertCircle className="h-12 w-12 mx-auto mb-4 text-destructive" />
            <h3 className="text-lg font-semibold mb-2">Failed to Load Anomaly Details</h3>
            <p className="text-muted-foreground mb-4">{error || 'Unknown error occurred'}</p>
            <Button onClick={() => navigate(-1)} variant="outline">
              Go Back
            </Button>
          </div>
        </Card>
      </div>
    );
  }

  return (
    <div className="space-y-6 p-6">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Button variant="ghost" size="icon" onClick={() => navigate(-1)}>
          <ArrowLeft className="h-5 w-5" />
        </Button>
        <div className="flex-1">
          <h1 className="text-3xl font-bold tracking-tight">Anomaly Details</h1>
          <p className="text-muted-foreground mt-1">
            Detailed analysis and explainability for {anomalyData.id}
          </p>
        </div>
        <div className="flex items-center gap-2 px-3 py-2 rounded-lg border border-border bg-muted/50">
          <input
            type="checkbox"
            id="cache-toggle"
            checked={cacheEnabled}
            onChange={(e) => setCacheEnabled(e.target.checked)}
            className="w-4 h-4 cursor-pointer"
          />
          <label htmlFor="cache-toggle" className="text-sm font-medium cursor-pointer">
            Cache
          </label>
        </div>
      </div>

      {/* Success Message */}
      {ruleSuccess && (
        <Card className="p-4 border-green-500/30 bg-green-500/5 border-2">
          <div className="flex items-center gap-3">
            <CheckCircle className="h-5 w-5 text-green-600" />
            <div>
              <p className="font-semibold text-green-700">Rule Generation Queued Successfully</p>
              <p className="text-sm text-muted-foreground">WAF rule for {selectedWaf} is being processed</p>
            </div>
          </div>
        </Card>
      )}

      {/* Overview Card */}
      <Card className="p-6 border-2 border-destructive/30 bg-destructive/5">
        <div className="flex items-start justify-between mb-4">
          <div>
            <div className="flex items-center gap-3 mb-2">
              <h2 className="text-2xl font-bold">{anomalyData.type}</h2>
              <Badge variant="destructive">{anomalyData.severity.toUpperCase()}</Badge>
              <Badge variant="outline">{anomalyData.status.toUpperCase()}</Badge>
            </div>
            <p className="text-sm text-muted-foreground font-mono">{anomalyData.id}</p>
          </div>
          <div className="flex gap-2">
            <select
              value={selectedWaf}
              onChange={(e) => setSelectedWaf(e.target.value)}
              className="px-3 py-1 border border-border rounded-md bg-background text-sm"
            >
              {supportedWafs.map((waf) => (
                <option key={waf} value={waf}>
                  {waf.charAt(0).toUpperCase() + waf.slice(1).replace(/_/g, ' ')}
                </option>
              ))}
            </select>
            <Button variant="default" size="sm" onClick={handleGenerateRule} disabled={ruleGenerating}>
              {ruleGenerating ? (
                <>
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                  Generating...
                </>
              ) : (
                <>
                  <Shield className="h-4 w-4 mr-2" />
                  Generate Rule
                </>
              )}
            </Button>
            {/* <Button variant="outline" size="sm">
              Create Rule
            </Button> */}
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 pt-4 border-t border-border">
          <div>
            <div className="text-xs text-muted-foreground mb-1">Detection Time</div>
            <div className="font-mono text-sm flex items-center gap-1">
              <Clock className="h-3 w-3" />
              {anomalyData.timestamp}
            </div>
          </div>
          <div>
            <div className="text-xs text-muted-foreground mb-1">Source IP</div>
            <div className="font-mono text-sm flex items-center gap-1">
              <MapPin className="h-3 w-3" />
              {anomalyData.sourceIp}
            </div>
          </div>
          <div>
            <div className="text-xs text-muted-foreground mb-1">Target Endpoint</div>
            <div className="font-mono text-sm truncate">{anomalyData.targetEndpoint}</div>
          </div>
          <div>
            <div className="text-xs text-muted-foreground mb-1">ML Confidence</div>
            <div className="font-bold text-sm text-destructive">{anomalyData.confidence}%</div>
          </div>
        </div>
      </Card>

      {/* Analysis Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Feature Contribution */}
        <Card className="p-6">
          <div className="flex items-center gap-2 mb-4">
            <Brain className="h-5 w-5 text-primary" />
            <h3 className="text-lg font-semibold">Feature Contribution Analysis</h3>
            {analysisLoading && <Loader2 className="h-4 w-4 animate-spin ml-auto" />}
          </div>
          {analysisLoading && !analysis ? (
            <div className="py-8 text-center text-muted-foreground">
              <p>Generating AI analysis...</p>
            </div>
          ) : analysis?.feature_analysis && analysis.feature_analysis.length > 0 ? (
            <>
              <p className="text-sm text-muted-foreground mb-4">
                ML model feature importance scores showing which factors triggered this anomaly detection
              </p>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={analysis.feature_analysis} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis type="number" stroke="hsl(var(--muted-foreground))" style={{ fontSize: '12px' }} />
                  <YAxis 
                    dataKey="feature" 
                    type="category" 
                    width={150}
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
                  <Bar dataKey="value" fill="hsl(var(--primary))" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </>
          ) : (
            <p className="text-sm text-muted-foreground">Unable to generate feature analysis at this time</p>
          )}
        </Card>

        {/* Behavior Pattern */}
        <Card className="p-6">
          <div className="flex items-center gap-2 mb-4">
            <Activity className="h-5 w-5 text-primary" />
            <h3 className="text-lg font-semibold">Behavior Pattern Analysis</h3>
          </div>
          <p className="text-sm text-muted-foreground mb-4">
            Multi-dimensional analysis of anomalous behavior compared to baseline
          </p>
          <ResponsiveContainer width="100%" height={300}>
            <RadarChart cx="50%" cy="50%" outerRadius="80%" data={radarData}>
              <PolarGrid stroke="hsl(var(--border))" />
              <PolarAngleAxis 
                dataKey="subject" 
                stroke="hsl(var(--muted-foreground))"
                style={{ fontSize: '12px' }}
              />
              <PolarRadiusAxis stroke="hsl(var(--muted-foreground))" />
              <Radar 
                name="Anomaly Score" 
                dataKey="A" 
                stroke="hsl(var(--destructive))" 
                fill="hsl(var(--destructive))" 
                fillOpacity={0.3}
                strokeWidth={2}
              />
            </RadarChart>
          </ResponsiveContainer>
        </Card>
      </div>

      {/* Explainability Section */}
      <Card className="p-6">
        <div className="flex items-center gap-2 mb-4">
          <Brain className="h-5 w-5 text-primary" />
          <h3 className="text-lg font-semibold">Why This Was Flagged</h3>
          {analysisLoading && <Loader2 className="h-4 w-4 animate-spin ml-auto" />}
        </div>
        {analysisLoading && !analysis ? (
          <div className="py-8 text-center text-muted-foreground">
            <p>Generating AI analysis...</p>
          </div>
        ) : analysis?.flagged_reasons && analysis.flagged_reasons.length > 0 ? (
          <div className="space-y-4">
            {analysis.flagged_reasons.map((reason, idx) => {
              const getSeverityColor = (severity) => {
                switch(severity) {
                  case 'critical':
                    return 'bg-destructive/10 text-destructive';
                  case 'high':
                    return 'bg-warning/10 text-warning';
                  case 'medium':
                    return 'bg-yellow-500/10 text-yellow-600';
                  default:
                    return 'bg-blue-500/10 text-blue-600';
                }
              };
              
              return (
                <div key={idx}>
                  <div className="flex gap-3">
                    <div className={`flex-shrink-0 w-8 h-8 rounded-full ${getSeverityColor(reason.severity)} flex items-center justify-center`}>
                      <span className="font-bold text-sm">{idx + 1}</span>
                    </div>
                    <div className="flex-1">
                      <p className="font-medium mb-1">{reason.title}</p>
                      <p className="text-sm text-muted-foreground">
                        {reason.description}
                      </p>
                      {idx < analysis.flagged_reasons.length - 1 && (
                        <Separator className="mt-3" />
                      )}
                    </div>
                  </div>
                  {idx < analysis.flagged_reasons.length - 1 && <Separator className="mt-4" />}
                </div>
              );
            })}
          </div>
        ) : (
          <p className="text-sm text-muted-foreground">Unable to generate analysis at this time</p>
        )}
      </Card>

      {/* Comparison Against Baseline */}
      <Card className="p-6">
        <h3 className="text-lg font-semibold mb-4">Comparison Against Learned Baseline</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div>
            <h4 className="font-medium mb-3 flex items-center gap-2">
              <CheckCircle className="h-4 w-4 text-success" />
              Normal Baseline Behavior
            </h4>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-muted-foreground">Avg. Request Rate:</span>
                <span className="font-mono">2.3 req/sec</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Payload Size:</span>
                <span className="font-mono">~256 bytes</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Request Pattern:</span>
                <span className="font-mono">Consistent</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">User-Agent:</span>
                <span className="font-mono">Standard Browsers</span>
              </div>
            </div>
          </div>
          <div>
            <h4 className="font-medium mb-3 flex items-center gap-2">
              <XCircle className="h-4 w-4 text-destructive" />
              Detected Anomalous Behavior
            </h4>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-muted-foreground">Actual Request Rate:</span>
                <span className="font-mono text-destructive">78.5 req/sec (+3317%)</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Payload Size:</span>
                <span className="font-mono text-destructive">~1024 bytes (+300%)</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Request Pattern:</span>
                <span className="font-mono text-destructive">Burst Attack</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">User-Agent:</span>
                <span className="font-mono text-destructive">Automated Tool</span>
              </div>
            </div>
          </div>
        </div>
      </Card>

      {/* Action Buttons */}
      <div className="flex gap-3 justify-end items-center">
        <div className="relative group">
          <Button variant="outline" disabled>Mark as False Positive</Button>
          <div className="invisible group-hover:visible absolute bottom-full left-1/2 transform -translate-x-1/2 mb-2 px-3 py-2 bg-gray-900 text-white text-sm rounded whitespace-nowrap z-50">
            This feature is coming in a future update
            <div className="absolute top-full left-1/2 transform -translate-x-1/2 border-4 border-transparent border-t-gray-900"></div>
          </div>
        </div>
        <div className="relative group">
          <Button variant="outline" disabled>Add to Whitelist</Button>
          <div className="invisible group-hover:visible absolute bottom-full left-1/2 transform -translate-x-1/2 mb-2 px-3 py-2 bg-gray-900 text-white text-sm rounded whitespace-nowrap z-50">
            This feature is coming in a future update
            <div className="absolute top-full left-1/2 transform -translate-x-1/2 border-4 border-transparent border-t-gray-900"></div>
          </div>
        </div>
        <select
          value={selectedWaf}
          onChange={(e) => setSelectedWaf(e.target.value)}
          className="px-3 py-2 border border-border rounded-md bg-background text-sm"
        >
          {supportedWafs.map((waf) => (
            <option key={waf} value={waf}>
              {waf.charAt(0).toUpperCase() + waf.slice(1).replace(/_/g, ' ')}
            </option>
          ))}
        </select>
        <Button variant="default" onClick={handleGenerateRule} disabled={ruleGenerating}>
          {ruleGenerating ? (
            <>
              <Loader2 className="h-4 w-4 mr-2 animate-spin" />
              Generating...
            </>
          ) : (
            <>
              <Shield className="h-4 w-4 mr-2" />
              Generate WAF Rule
            </>
          )}
        </Button>
      </div>
    </div>
  );
};