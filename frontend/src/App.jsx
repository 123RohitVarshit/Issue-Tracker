import { useState } from 'react'

const API_BASE = '/api'

function App() {
  const [repoUrl, setRepoUrl] = useState('')
  const [token, setToken] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [data, setData] = useState(null)
  const [filters, setFilters] = useState({
    status: 'all',
    hasPR: 'all',
    search: ''
  })

  const analyzeRepo = async () => {
    if (!repoUrl.trim()) return

    setLoading(true)
    setError(null)

    try {
      const params = new URLSearchParams({ repo: repoUrl })
      if (token.trim()) {
        params.append('token', token)
      }

      const response = await fetch(`${API_BASE}/analyze?${params}`)

      if (!response.ok) {
        const err = await response.json()
        throw new Error(err.detail || 'Failed to fetch data')
      }

      const result = await response.json()
      setData(result)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const handleKeyPress = (e) => {
    if (e.key === 'Enter') {
      analyzeRepo()
    }
  }

  const filteredIssues = data?.issues?.filter(issue => {
    if (filters.status !== 'all' && issue.state !== filters.status) {
      return false
    }
    if (filters.hasPR === 'yes' && issue.linked_prs.length === 0) {
      return false
    }
    if (filters.hasPR === 'no' && issue.linked_prs.length > 0) {
      return false
    }
    if (filters.search && !issue.title.toLowerCase().includes(filters.search.toLowerCase())) {
      return false
    }
    return true
  })

  return (
    <div className="container">
      <header className="header">
        <h1>🔍 GSoC Issue & PR Tracker</h1>
        <p>Find issues and their linked pull requests in GitHub repositories</p>
      </header>

      <section className="input-section">
        <div className="input-group">
          <div className="input-wrapper">
            <label>GitHub Repository</label>
            <input
              type="text"
              placeholder="e.g., https://github.com/facebook/react or facebook/react"
              value={repoUrl}
              onChange={(e) => setRepoUrl(e.target.value)}
              onKeyPress={handleKeyPress}
            />
          </div>
          <div className="input-wrapper" style={{ maxWidth: '250px' }}>
            <label>GitHub Token (optional)</label>
            <input
              type="password"
              placeholder="For higher rate limits"
              value={token}
              onChange={(e) => setToken(e.target.value)}
            />
          </div>
          <div style={{ display: 'flex', alignItems: 'flex-end' }}>
            <button
              className="btn btn-primary"
              onClick={analyzeRepo}
              disabled={loading || !repoUrl.trim()}
            >
              {loading ? 'Analyzing...' : 'Analyze'}
            </button>
          </div>
        </div>
        <p className="token-hint">
          Get a token at <a href="https://github.com/settings/tokens" target="_blank" rel="noopener noreferrer">github.com/settings/tokens</a> for higher rate limits (60→5000 req/hr)
        </p>
      </section>

      {error && (
        <div className="error">
          {error}
        </div>
      )}

      {loading && (
        <div className="loading">
          <div className="spinner"></div>
          <p>Fetching issues and PRs...</p>
        </div>
      )}

      {data && !loading && (
        <>
          <section className="stats">
            <div className="stat">
              <span className="stat-value">{data.stats.total_issues}</span>
              <span className="stat-label">Total Issues</span>
            </div>
            <div className="stat">
              <span className="stat-value" style={{ color: '#3fb950' }}>{data.stats.open_issues}</span>
              <span className="stat-label">Open</span>
            </div>
            <div className="stat">
              <span className="stat-value" style={{ color: '#f85149' }}>{data.stats.closed_issues}</span>
              <span className="stat-label">Closed</span>
            </div>
            <div className="stat">
              <span className="stat-value" style={{ color: '#a371f7' }}>{data.stats.issues_with_prs}</span>
              <span className="stat-label">With PR</span>
            </div>
            <div className="stat">
              <span className="stat-value" style={{ color: '#d29922' }}>{data.stats.issues_without_prs}</span>
              <span className="stat-label">Without PR</span>
            </div>
            <div className="rate-limit">
              API: {data.rate_limit.remaining}/{data.rate_limit.limit} remaining
            </div>
          </section>

          <section className="filters">
            <div className="filter-group">
              <label>Status:</label>
              <select
                value={filters.status}
                onChange={(e) => setFilters({ ...filters, status: e.target.value })}
              >
                <option value="all">All</option>
                <option value="open">Open</option>
                <option value="closed">Closed</option>
              </select>
            </div>
            <div className="filter-group">
              <label>Has PR:</label>
              <select
                value={filters.hasPR}
                onChange={(e) => setFilters({ ...filters, hasPR: e.target.value })}
              >
                <option value="all">All</option>
                <option value="yes">Yes</option>
                <option value="no">No</option>
              </select>
            </div>
            <div className="filter-group">
              <label>Search:</label>
              <input
                type="text"
                placeholder="Filter by title..."
                value={filters.search}
                onChange={(e) => setFilters({ ...filters, search: e.target.value })}
              />
            </div>
          </section>

          <section className="issues-list">
            {filteredIssues.length === 0 ? (
              <div className="empty">
                No issues found matching your filters
              </div>
            ) : (
              filteredIssues.map(issue => (
                <IssueCard key={issue.number} issue={issue} />
              ))
            )}
          </section>
        </>
      )}

      {!data && !loading && !error && (
        <div className="empty">
          Enter a GitHub repository URL above to get started
        </div>
      )}
    </div>
  )
}

function IssueCard({ issue }) {
  const formatDate = (dateStr) => {
    if (!dateStr) return ''
    const date = new Date(dateStr)
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
  }

  const getPRStatusClass = (pr) => {
    if (pr.merged) return 'pr-merged'
    if (pr.state === 'open') return 'pr-open'
    return 'pr-closed'
  }

  const getPRStatusText = (pr) => {
    if (pr.merged) return '✓ Merged'
    if (pr.state === 'open') return '○ Open'
    return '✗ Closed'
  }

  return (
    <div className="issue-card">
      <div className="issue-header">
        <span className="issue-number">#{issue.number}</span>
        <span className="issue-title">
          <a href={issue.html_url} target="_blank" rel="noopener noreferrer">
            {issue.title}
          </a>
        </span>
      </div>
      
      <div className="issue-meta">
        {issue.labels.map((label, idx) => (
          <span
            key={idx}
            className="label"
            style={{
              backgroundColor: `#${label.color}30`,
              color: `#${label.color}`,
              border: `1px solid #${label.color}`
            }}
          >
            {label.name}
          </span>
        ))}
        <span className={`status-badge ${issue.state === 'open' ? 'status-open' : 'status-closed'}`}>
          {issue.state === 'open' ? '○ Open' : '✗ Closed'}
        </span>
        <span style={{ color: 'var(--text-secondary)' }}>
          {formatDate(issue.created_at)}
        </span>
      </div>

      <div className="linked-prs">
        <div className="linked-prs-title">Linked Pull Requests</div>
        
        {issue.linked_prs.length === 0 ? (
          <div className="no-pr">No PR linked yet</div>
        ) : (
          issue.linked_prs.map(pr => (
            <div key={pr.number} className="pr-card">
              <span className="pr-number">#{pr.number}</span>
              <span className="pr-title">
                <a href={pr.html_url} target="_blank" rel="noopener noreferrer">
                  {pr.title}
                </a>
              </span>
              <span className={`pr-status ${getPRStatusClass(pr)}`}>
                {getPRStatusText(pr)}
              </span>
              {pr.summary && (
                <div className="pr-summary">
                  {pr.summary}...
                </div>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  )
}

export default App
