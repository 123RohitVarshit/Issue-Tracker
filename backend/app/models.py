from typing import Optional
from pydantic import BaseModel


class LabelModel(BaseModel):
    """GitHub label representation"""
    name: str
    color: str


class IssueModel(BaseModel):
    """GitHub issue representation"""
    number: int
    title: str
    state: str
    body: Optional[str] = None
    labels: list[LabelModel]
    created_at: str
    closed_at: Optional[str] = None
    html_url: str


class PRModel(BaseModel):
    """GitHub pull request representation"""
    number: int
    title: str
    state: str
    merged: bool
    merged_at: Optional[str] = None
    closed_at: Optional[str] = None
    created_at: str
    html_url: str
    body: Optional[str] = None


class LinkedPR(BaseModel):
    """PR linked to an issue"""
    number: int
    title: str
    state: str
    merged: bool
    html_url: str
    summary: str


class IssueWithPRs(BaseModel):
    """Issue with its linked PRs"""
    number: int
    title: str
    state: str
    body: Optional[str] = None
    labels: list[LabelModel]
    created_at: str
    closed_at: Optional[str] = None
    html_url: str
    linked_prs: list[LinkedPR]


class RepoStats(BaseModel):
    """Repository statistics"""
    total_issues: int
    open_issues: int
    closed_issues: int
    issues_with_prs: int
    issues_without_prs: int


class RateLimitInfo(BaseModel):
    """GitHub API rate limit info"""
    remaining: int
    limit: int
    reset_time: Optional[str] = None


class AnalyzeResponse(BaseModel):
    """Response for analyze endpoint"""
    owner: str
    repo: str
    issues: list[IssueWithPRs]
    stats: RepoStats
    rate_limit: RateLimitInfo


class ErrorResponse(BaseModel):
    """Error response"""
    error: str
    message: str
