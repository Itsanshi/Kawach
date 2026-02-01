import React, { useState, useEffect } from 'react';
import { Card } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import { Button } from '../components/ui/button';
import { ScrollArea } from '../components/ui/scroll-area';
import { Separator } from '../components/ui/separator';
import { Textarea } from '../components/ui/textarea';
import { 
  FileCheck, 
  AlertTriangle,
  CheckCircle,
  XCircle,
  Edit,
  Code,
  ChevronDown,
  ChevronUp,
  Loader2
} from 'lucide-react';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:3002';

const mockRecommendations = [
  {
    id: 'RULE-2024-089',
    title: 'Block SQL Injection Pattern',
    description: 'Block requests containing SQL injection patterns detected from anomaly ANO-2024-1547',
    confidence: 97,
    triggerPattern: 'SQL Injection attempts from IP 203.45.67.89',
    affectedAnomalies: ['ANO-2024-1547', 'ANO-2024-1532'],
    impact: 'High',
    ruleType: 'Block',
    wafRule: `SecRule REQUEST_BODY "@rx (?i)(\\\\\\\\\\|\\\\\\\\\\|\\\\(|\\\\)|\\\\'|\\\\\\\\\\\\\\\"|;|\\\\<|\\\\>|\\\\^|union|select|insert|update|delete|drop|create|exec)" \\\\\\\\\\n    \"id:100001,\\\\\\\\\\n    phase:2,\\\\\\\\\\n    block,\\\\\\\\\\n    msg:'SQL Injection Attack Detected',\\\\\\\\\\n    severity:'CRITICAL'\"`,
    status: 'pending'
  },
  {
    id: 'RULE-2024-088',
    title: 'Rate Limit for IP 192.168.1.145',
    description: 'Apply strict rate limiting to IP showing abnormal traffic patterns',
    confidence: 89,
    triggerPattern: 'Unusual traffic volume from specific IP',
    affectedAnomalies: ['ANO-2024-1546'],
    impact: 'Medium',
    ruleType: 'Rate Limit',
    wafRule: `SecAction "id:100002,phase:1,nolog,pass,initcol:ip=%{REMOTE_ADDR}"\\\\n\\nSecRule IP:REQUEST_COUNT "@gt 100" \\\\\\\\\\n    \"id:100003,\\\\\\\\\\n    phase:2,\\\\\\\\\\n    deny,status:429,\\\\\\\\\\n    msg:'Rate limit exceeded',\\\\\\\\\\n    setvar:ip.request_count=+1\"`,
    status: 'pending'
  },
  {
    id: 'RULE-2024-087',
    title: 'Block XSS Attack Vector',
    description: 'Block cross-site scripting attempts on comment endpoint',
    confidence: 92,
    triggerPattern: 'XSS patterns in POST requests to /api/comments',
    affectedAnomalies: ['ANO-2024-1544'],
    impact: 'High',
    ruleType: 'Block',
    wafRule: `SecRule REQUEST_BODY "@rx (?i)(<script|javascript:|onerror=|onload=)" \\\\\\\\\\n    \"id:100004,\\\\\\\\\\n    phase:2,\\\\\\\\\\n    block,\\\\\\\\\\n    msg:'XSS Attack Detected',\\\\\\\\\\n    severity:'HIGH'\"`,
    status: 'pending'
  },
  {
    id: 'RULE-2024-086',
    title: 'Geo-block Multiple Suspicious IPs',
    description: 'Block multiple IPs involved in coordinated DDoS pattern',
    confidence: 95,
    triggerPattern: 'DDoS pattern from coordinated IP range',
    affectedAnomalies: ['ANO-2024-1543'],
    impact: 'Critical',
    ruleType: 'Geo-block',
    wafRule: `SecRule REMOTE_ADDR "@ipMatch 203.45.0.0/16" \\\\\\\\\\n    \"id:100005,\\\\\\\\\\n    phase:1,\\\\\\\\\\n    deny,status:403,\\\\\\\\\\n    msg:'Blocked suspicious IP range'\"`,
    status: 'pending'
  }
];

export const Recommendations = () => {
  const [rules, setRules] = useState([]);
  const [expandedRules, setExpandedRules] = useState({});
  const [editingRule, setEditingRule] = useState(null);
  const [loading, setLoading] = useState(true);
  const [processingRule, setProcessingRule] = useState(null);
  const [error, setError] = useState(null);

  // Fetch recommendations from API
  useEffect(() => {
    const fetchRecommendations = async () => {
      try {
        setLoading(true);
        const response = await fetch(`${API_BASE_URL}/rules/generated?include_content=true`);
        
        if (!response.ok) {
          throw new Error('Failed to fetch recommendations');
        }
        
        const data = await response.json();
        
        // Transform API response to component format
        const transformedRules = (data.items || []).map((item, index) => {
          // Extract rule metadata from content
          const content = item.rule_content || '';
          const anomalyScoreMatch = content.match(/Anomaly Score: ([\d.]+)/);
          const reasonsMatch = content.match(/Reasons: (.+)(?:\n|$)/);
          
          return {
            id: item.rule_id || `RULE-${index}`,
            title: `WAF Rule - ${item.waf_type.toUpperCase()}`,
            description: `Generated ML rule from request ${item.request_id}`,
            confidence: anomalyScoreMatch ? Math.round(parseFloat(anomalyScoreMatch[1]) * 100) : 85,
            triggerPattern: reasonsMatch ? reasonsMatch[1] : 'ML-detected anomaly',
            affectedAnomalies: [item.request_id],
            impact: 'High',
            ruleType: 'Block',
            wafRule: item.rule_content || '',
            status: 'pending',
            wafType: item.waf_type,
            requestId: item.request_id,
            generatedDate: item.date,
            modifiedTime: item.modified_time
          };
        });
        
        setRules(transformedRules);
        setError(null);
      } catch (err) {
        console.error('Error fetching recommendations:', err);
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };
    
    fetchRecommendations();
  }, []);

  const handleApprove = async (ruleId, requestId) => {
    try {
      setProcessingRule(ruleId);
      
      const response = await fetch(`${API_BASE_URL}/admin/rules/approve`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          request_id: requestId,
          approved: true,
          admin_id: '01',
          admin_notes: 'This rule has been approved'
        })
      });

      if (!response.ok) {
        throw new Error('Failed to approve rule');
      }

      // Update rule status in UI
      setRules(rules.map(rule => 
        rule.id === ruleId ? { ...rule, status: 'approved' } : rule
      ));
    } catch (error) {
      console.error('Error approving rule:', error);
    } finally {
      setProcessingRule(null);
    }
  };

  const handleReject = async (ruleId, requestId) => {
    try {
      setProcessingRule(ruleId);
      
      const response = await fetch(`${API_BASE_URL}/admin/rules/approve`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          request_id: requestId,
          approved: false,
          admin_id: '01',
          admin_notes: 'This rule has been rejected'
        })
      });

      if (!response.ok) {
        throw new Error('Failed to reject rule');
      }

      // Update rule status in UI
      setRules(rules.map(rule => 
        rule.id === ruleId ? { ...rule, status: 'rejected' } : rule
      ));
    } catch (error) {
      console.error('Error rejecting rule:', error);
    } finally {
      setProcessingRule(null);
    }
  };

  const toggleExpand = (ruleId) => {
    setExpandedRules(prev => ({
      ...prev,
      [ruleId]: !prev[ruleId]
    }));
  };

  const getImpactVariant = (impact) => {
    switch (impact.toLowerCase()) {
      case 'critical': return 'destructive';
      case 'high': return 'warning';
      case 'medium': return 'default';
      default: return 'outline';
    }
  };

  const getStatusVariant = (status) => {
    switch (status) {
      case 'approved': return 'success';
      case 'rejected': return 'destructive';
      default: return 'outline';
    }
  };

  return (
    <div className="space-y-6 p-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Rule Recommendations</h1>
        <p className="text-muted-foreground mt-1">
          ML-generated security rules based on detected anomalies
        </p>
      </div>

      {/* Loading State */}
      {loading && (
        <Card className="p-12">
          <div className="flex items-center justify-center gap-3">
            <Loader2 className="h-6 w-6 animate-spin text-primary" />
            <p className="text-muted-foreground">Loading recommendations...</p>
          </div>
        </Card>
      )}

      {/* Error State */}
      {error && !loading && (
        <Card className="p-6 border-destructive/30 bg-destructive/5">
          <div className="flex items-center gap-3">
            <AlertTriangle className="h-5 w-5 text-destructive" />
            <div>
              <p className="font-semibold text-destructive">Failed to Load Recommendations</p>
              <p className="text-sm text-muted-foreground">{error}</p>
            </div>
          </div>
        </Card>
      )}

      {/* Stats */}
      {!loading && (
        <>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <Card className="p-4">
              <div className="text-sm text-muted-foreground mb-1">Pending Review</div>
              <div className="text-2xl font-bold">{rules.filter(r => r.status === 'pending').length}</div>
            </Card>
            <Card className="p-4 border-2 border-green-500/30 bg-green-500/5">
              <div className="text-sm text-muted-foreground mb-1">Approved</div>
              <div className="text-2xl font-bold">{rules.filter(r => r.status === 'approved').length}</div>
            </Card>
            <Card className="p-4">
              <div className="text-sm text-muted-foreground mb-1">Rejected</div>
              <div className="text-2xl font-bold">{rules.filter(r => r.status === 'rejected').length}</div>
            </Card>
            <Card className="p-4 border-2 border-primary/30 bg-primary/5">
              <div className="text-sm text-muted-foreground mb-1">Total Rules</div>
              <div className="text-2xl font-bold">{rules.length}</div>
            </Card>
          </div>

          {/* Rules List */}
          <div className="space-y-4">
            {rules.length === 0 ? (
              <Card className="p-12">
                <div className="text-center">
                  <FileCheck className="h-12 w-12 mx-auto mb-4 text-muted-foreground" />
                  <p className="text-muted-foreground">No recommendations available</p>
                </div>
              </Card>
            ) : (
              rules.map((rule) => (
                <Card key={rule.id} className="p-6">
                  <div className="space-y-4">
                    {/* Rule Header */}
                    <div className="flex items-start justify-between">
                      <div className="flex-1">
                        <div className="flex items-center gap-3 mb-2">
                          <h3 className="text-lg font-semibold">{rule.title}</h3>
                          <Badge variant={getImpactVariant(rule.impact)}>
                            {rule.impact.toUpperCase()} IMPACT
                          </Badge>
                          <Badge variant={getStatusVariant(rule.status)}>
                            {rule.status.toUpperCase()}
                          </Badge>
                        </div>
                        <p className="text-sm text-muted-foreground font-mono mb-2">{rule.id}</p>
                        <p className="text-sm">{rule.description}</p>
                      </div>
                    </div>

                    {/* Rule Details */}
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-4 pt-4 border-t border-border">
                      <div>
                        <div className="text-xs text-muted-foreground mb-1">ML Confidence</div>
                        <div className="font-bold">{rule.confidence}%</div>
                      </div>
                      <div>
                        <div className="text-xs text-muted-foreground mb-1">WAF Type</div>
                        <div className="font-medium">{rule.wafType}</div>
                      </div>
                      <div>
                        <div className="text-xs text-muted-foreground mb-1">Generated Date</div>
                        <div className="font-medium text-xs">{rule.generatedDate}</div>
                      </div>
                      <div>
                        <div className="text-xs text-muted-foreground mb-1">Trigger Pattern</div>
                        <div className="font-medium text-xs truncate">{rule.triggerPattern}</div>
                      </div>
                    </div>

                    {/* Expandable WAF Rule */}
                    <div>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => toggleExpand(rule.id)}
                        className="w-full justify-between"
                      >
                        <span className="flex items-center gap-2">
                          <Code className="h-4 w-4" />
                          View WAF Rule Configuration
                        </span>
                        {expandedRules[rule.id] ? 
                          <ChevronUp className="h-4 w-4" /> : 
                          <ChevronDown className="h-4 w-4" />
                        }
                      </Button>
                      {expandedRules[rule.id] && (
                        <div className="mt-3 p-4 bg-muted rounded-md">
                          <pre className="text-xs font-mono overflow-x-auto whitespace-pre-wrap break-words">
                            <code>{rule.wafRule}</code>
                          </pre>
                        </div>
                      )}
                    </div>

                    {/* Action Buttons */}
                    {rule.status === 'pending' && (
                      <div className="flex gap-3 pt-4 border-t border-border">
                        <Button
                          variant="default"
                          onClick={() => handleApprove(rule.id, rule.requestId)}
                          disabled={processingRule === rule.id}
                          className="flex-1"
                        >
                          {processingRule === rule.id ? (
                            <>
                              <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                              Processing...
                            </>
                          ) : (
                            <>
                              <CheckCircle className="h-4 w-4 mr-2" />
                              Approve & Deploy
                            </>
                          )}
                        </Button>
                        <Button
                          variant="outline"
                          onClick={() => handleReject(rule.id, rule.requestId)}
                          disabled={processingRule === rule.id}
                        >
                          {processingRule === rule.id ? (
                            <>
                              <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                              Processing...
                            </>
                          ) : (
                            <>
                              <XCircle className="h-4 w-4 mr-2" />
                              Reject
                            </>
                          )}
                        </Button>
                      </div>
                    )}

                    {rule.status === 'approved' && (
                      <div className="pt-4 border-t border-border">
                        <Badge className="w-full justify-center py-2 bg-green-600">
                          <CheckCircle className="h-4 w-4 mr-2" />
                          Rule Approved - Ready for Deployment
                        </Badge>
                      </div>
                    )}

                    {rule.status === 'rejected' && (
                      <div className="pt-4 border-t border-border">
                        <Badge variant="destructive" className="w-full justify-center py-2">
                          <XCircle className="h-4 w-4 mr-2" />
                          Rule Rejected
                        </Badge>
                      </div>
                    )}
                  </div>
                </Card>
              ))
            )}
          </div>
        </>
      )}
    </div>
  );
};