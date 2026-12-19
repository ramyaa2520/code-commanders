export const spendTrend = [
  { month: 'Jul', actual: 3.1, forecast: 3.1 }, { month: 'Aug', actual: 3.4, forecast: 3.4 },
  { month: 'Sep', actual: 3.25, forecast: 3.25 }, { month: 'Oct', actual: 3.8, forecast: 3.8 },
  { month: 'Nov', actual: 4.15, forecast: 4.15 }, { month: 'Dec', actual: 4.6, forecast: 4.6 },
  { month: 'Jan', actual: null, forecast: 4.9 }, { month: 'Feb', actual: null, forecast: 5.15 },
];
export const services = [
  { name: 'Compute', amount: 184000, share: 38, color: '#6d8cff' },
  { name: 'Storage', amount: 112000, share: 23, color: '#35c6b0' },
  { name: 'Database', amount: 96000, share: 20, color: '#a78bfa' },
  { name: 'Networking', amount: 54000, share: 11, color: '#f5b84b' },
  { name: 'Other', amount: 39000, share: 8, color: '#8b9bb4' },
];
export const resources = [
  { id: 'i-0a91f2', name: 'checkout-api-prod', type: 'EC2 · m6i.2xlarge', region: 'ap-south-1', cpu: 8, memory: 34, monthly: 38400, status: 'Running', risk: 'Low' },
  { id: 'i-0b72c1', name: 'analytics-worker-03', type: 'EC2 · m5.2xlarge', region: 'ap-south-1', cpu: 7, memory: 22, monthly: 31200, status: 'Running', risk: 'Medium' },
  { id: 'i-0c33d8', name: 'staging-app-server', type: 'EC2 · t3.xlarge', region: 'ap-south-1', cpu: 4, memory: 18, monthly: 12600, status: 'Running', risk: 'Low' },
  { id: 'i-0d18a4', name: 'legacy-reporting-vm', type: 'EC2 · m5.4xlarge', region: 'ap-southeast-1', cpu: 3, memory: 12, monthly: 52800, status: 'Running', risk: 'High' },
  { id: 'i-0e81b6', name: 'batch-processing-02', type: 'EC2 · c6i.xlarge', region: 'ap-south-1', cpu: 68, memory: 61, monthly: 17400, status: 'Running', risk: 'Low' },
];
export const recommendations = [
  { id: 'REC-2048', resource: 'legacy-reporting-vm', issue: 'Consistently underutilized', action: 'Rightsize m5.4xlarge → m5.xlarge', saving: 26400, confidence: 94, risk: 'Medium', priority: 'High', status: 'Pending approval', detail: 'CPU averages 3% and memory averages 12% over the observed period. Validate reporting windows before resizing.' },
  { id: 'REC-2047', resource: 'staging-app-server', issue: 'Non-production idle hours', action: 'Schedule off-hours shutdown', saving: 4200, confidence: 91, risk: 'Low', priority: 'High', status: 'Pending approval', detail: 'The staging server has low activity outside the team work window. A schedule could reduce compute hours.' },
  { id: 'REC-2046', resource: 'archive-bucket-01', issue: 'Infrequently accessed objects', action: 'Move eligible objects to Glacier', saving: 7800, confidence: 87, risk: 'Low', priority: 'Medium', status: 'Approved', detail: 'Objects older than 180 days appear infrequently accessed. Confirm retrieval requirements and lifecycle policy.' },
];
