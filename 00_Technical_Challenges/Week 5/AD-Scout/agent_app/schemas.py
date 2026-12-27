"""The shapes of data that pass between the model, the workflow and the web page."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class RequestDetails(BaseModel):
    """What the engineer asked for. The first model call fills this in."""

    request_type: Literal["research", "prohibited", "out_of_scope", "unclear"]
    engine_id: str | None = Field(description="Engine named in this question, such as ENG-004. Null if not named.")
    record_time: str | None = Field(description="Time of the engine record named in this question, as HH:MM. Null if not named.")
    record: str | None = Field(description="Engine record this question asks to use, such as ENG-005-v2. Null if it doesn't ask for one.")
    scope: Literal["named", "same_as_before", "collection"]
    ad_ids: list[str] = Field(description="AD numbers named in this question or matched by topic. Empty otherwise.")
    public_check: bool = Field(description="True only if the engineer asks to check a public or outside source.")
    clarifying_question: str | None = Field(description="One short question if request_type is unclear. Null otherwise.")


class ShortCitation(BaseModel):
    """What the model writes. It leaves out the AD number, because its finding already gives one."""

    id: str = Field(description="Copied exactly from this directive's evidence_ids in the starting evidence or a retrieved passage, such as (c)(2)")
    supports: str = Field(description="What this paragraph or table row establishes, in one sentence")


class Citation(BaseModel):
    """The full citation. Python adds the AD number in agent_app/research.py."""

    ad_id: str
    evidence_id: str
    supports: str


class DraftFinding(BaseModel):
    ad_id: str
    label: Literal["Applies", "Does not apply", "Unresolved"]
    rationale: str
    engine_facts: list[str] = Field(description="Facts from the engine record that this finding relies on")
    actions_and_timing: list[str] = Field(description="Required actions with full deadlines. Empty unless the AD applies.")
    missing_evidence: list[str] = Field(description="What to obtain or verify. Empty unless the finding is Unresolved.")
    citations: list[ShortCitation] = Field(description="Paragraphs and table rows of this finding's directive")


class DraftReplacement(BaseModel):
    old_ad_id: str
    current_ad_id: str
    effective_date: str
    citations: list[ShortCitation] = Field(description="Paragraphs of the current directive")


class DraftAssessment(BaseModel):
    """The research agent's preliminary answer."""

    direct_answer: str = Field(description="What applies and the deciding reason for each directive, in two to four sentences. Answers the question first.")
    findings: list[DraftFinding] = Field(description="Exactly one finding for each directive under review")
    replacements: list[DraftReplacement] = Field(description="Superseded directives the engineer asked about. Usually empty.")
    engineer_review: list[str] = Field(description="One to three next steps, most urgent first")


class Finding(DraftFinding):
    citations: list[Citation]


class Replacement(DraftReplacement):
    citations: list[Citation]


class Assessment(DraftAssessment):
    """The same answer with full citations. The checks, the web page and the evaluation use this one."""

    findings: list[Finding]
    replacements: list[Replacement]


class PublicCheck(BaseModel):
    ad_id: str
    status: str
    requested_ad_published: bool = False
    replaced_by: str | None = None
    replaced_on: str | None = None
    retrieved_at: str
    source_urls: list[str]


class SourceText(BaseModel):
    """The published wording behind a citation, so the engineer can check it."""

    ad_id: str
    evidence_id: str
    wording: str
    source_url: str


class NextStep(BaseModel):
    """One step the engineer sees. Steps that Python adds carry citations, because no finding cites them."""

    text: str
    citations: list[Citation] = []


class Report(BaseModel):
    """What the application returns for every question, including refusals and failures."""

    status: Literal["complete", "incomplete", "refused", "clarification", "failed"]
    message: str
    assessment: Assessment | None = None
    engine_id: str | None = None
    configuration_id: str | None = None
    assessment_date: str
    directives_checked: list[str] = []
    scope: str = ""
    requested_record: str | None = None  # set when no review ran, so the page's picker can show the record asked for
    next_steps: list[NextStep] = []  # the model's engineer_review plus any step Python adds
    problems: list[str] = []
    notes: list[str] = []
    public_checks: list[PublicCheck] = []
    sources: list[SourceText] = []
    tool_calls: list[str] = []
    seconds: float = 0.0
