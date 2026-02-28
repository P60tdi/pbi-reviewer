PRD
Power BI Model Reviewer & Rebuild Assistant

Version: 1.0
Status: Draft → Implementation
Target User: Advanced Power BI developer rebuilding large models
Primary Goal: Rebuild large Power BI models safely by identifying necessary components and generating scripts to implement improvements

1. Vision

A VS Code extension with a Python analysis engine that:

Analyzes PBIP/TMDL Power BI projects offline

Determines what is actually used

Recommends model improvements

Allows selection of changes

Generates:

Tabular Editor 2.25 scripts

Patched PBIP projects

Rebuild plans

Documentation

The tool should allow a developer who lost overview of a large model to:

Understand dependencies

Identify unused queries/measures/columns

Improve model structure

Safely rename objects

Simplify Power Query

Rebuild model cleanly

2. Scope
Included
Model analysis

Tables

Columns

Measures

Relationships

Hierarchies

Roles (RLS)

Calculation groups

Report analysis

Visual bindings

Filters

Slicers

Tooltips

Drillthrough

Pages

Recommendations

Unused objects

Naming improvements

Display folders

Formatting

Relationships

M improvements

Output

TE2 script

Patched PBIP

Markdown report

JSON audit

Not Included (Phase 1)

Live XMLA connections

VertiPaq statistics

Automatic M execution

Fabric API integration

3. Architecture
High-Level Architecture
VS Code Extension
   ↓
Python Engine (Local)
   ↓
PBIP Filesystem
Components
VS Code Extension

Language:

TypeScript

Responsibilities:

UI

Commands

Webview

Script preview

Action selection

Python Engine

Language:

Python 3.11+

Responsibilities:

PBIP parsing

Dependency graph

Rule engine

AI advisor

Script generator

Report patcher

4. Repository Structure
pbi-reviewer/

 vscode-ext/

 python-engine/

 docs/

 samples/

 .github/
Python Engine Structure
python-engine/

 pbi_reviewer_engine/

  core/
   actions.py
   model.py

  scan/
   semantic_scan.py
   report_scan.py
   dax_dependencies.py

  rules/
   unused_objects.py
   naming_rules.py
   folder_rules.py
   formatting_rules.py
   relationship_rules.py

  gen/
   te2_script.py

  patch/
   report_patch.py

  ai/
   ai_advisor.py

  app.py
5. Core Concepts
Action

Everything is represented as an Action.

Action

Fields:

Field	Description
id	unique id
type	action type
scope	model/report/both
target	object
params	parameters
reason	explanation
risk	safe/medium/high
confidence	0-1
Example Action
RenameMeasure
{
 "id": "A001",
 "type": "RenameMeasure",
 "scope": ["model","report"],
 "target":
 {
   "table":"_Measures",
   "measure":"Sales"
 },
 "params":
 {
   "newName":"Total Sales"
 },
 "risk":"medium",
 "confidence":0.85
}
6. Functional Requirements
FR1 Project Detection

Extension detects PBIP projects automatically.

Conditions:

Workspace contains:

*.pbip

or

*.SemanticModel
FR2 Scan Project

Command:

PBI Reviewer: Scan Project

Engine must extract:

Tables
Model.Tables
Columns
Table.Columns
Measures
Table.Measures
Relationships
Model.Relationships
FR3 Scan Report Usage

Extract:

Used:

Tables

Columns

Measures

From:

*.Report/

Sources:

Visual queries

Filters

Slicers

Drillthrough

FR4 Dependency Graph

Build graph:

Measure -> Measure
Measure -> Column
Column -> Table

Transitive closure.

Output:

Used objects
Unused objects
FR5 Unused Measures Detection

Unused if:

Not referenced in:

Report

Measures

RLS

Output:

Action:

DeleteUnusedMeasure

Risk:

Safe
FR6 Unused Columns Detection

Unused if:

Not referenced in:

Report

Measures

Relationships

SortByColumn

Hierarchies

Action:

HideColumn

Risk:

Safe
FR7 Naming Recommendations

Detect:

Bad names:

Sales1
Measure2
Value
Test
Column3

AI suggests improvements.

Action:

RenameMeasure

Scope:

Model + Report
FR8 Display Folder Recommendations

Infer folders:

Rules:

Date -> Time Intelligence
% -> KPIs
Total -> Base Measures

Action:

SetDisplayFolder

Risk:

Safe

FR9 Format String Recommendations

Detect:

DIVIDE -> %
Count -> integer
Amount -> currency

Action:

SetFormatString

Risk:

Safe

FR10 Relationship Recommendations

Detect candidate relationships:

Conditions:

Same name:

CustomerID

Compatible type.

Action:

CreateRelationship

Risk:

Medium

FR11 Power Query Recommendations

Detect:

Unused queries

Queries only used as staging

Late column removal

Output:

MRewriteSuggestion

Risk:

Advisory

FR12 Script Generation

Command:

Generate Script

Output:

apply_changes_te2.cs
Script Properties

Must:

Be re-runnable

Use annotations

Example:

SetAnnotation("PBI_REVIEW","1")
FR13 Report Patching

Required for renames.

Must update:

Visual bindings

Filters

Slicers

Output:

patched_pbip/
FR14 Bundle Export

Command:

Export Bundle

Produces:

review/
 apply_changes.cs
 patched_project/
 report.md
 audit.json
7 Nonfunctional Requirements
NFR1 Offline

Must work without internet.

AI optional.

NFR2 Performance

Target:

Large model:

200 tables

3000 columns

800 measures

Scan time:

<10 sec
NFR3 Safety

Never modify original PBIP.

Always:

patched_copy
NFR4 Determinism

Same input → same recommendations.

Except AI.

8 AI Requirements
AI Scope

AI may suggest:

Renames

Folders

Formatting

Relationships

M improvements

AI Output Format

Must match Action schema.

AI Restrictions

AI:

Never edits files directly.

9 VS Code UI Requirements
Sidebar View
Power BI Reviewer

Sections:

Scan

Findings

AI Suggestions

Script

Recommendations View

Each item:

Shows:

Object

Change

Reason

Risk

Checkbox

Script Preview

Live updated.

10 MVP Scope

Must include:

✔ Scan PBIP
✔ Detect unused objects
✔ Folder suggestions
✔ Format suggestions
✔ Generate TE2 script

11 Phase 2

✔ Renames + report patching
✔ AI advisor
✔ Relationship suggestions

12 Phase 3

✔ M code rewriting
✔ Connected profiling
✔ VertiPaq stats

13 Acceptance Criteria

MVP complete when:

User can:

1 Open PBIP

2 Click scan

3 See:

Unused measures
Unused columns

4 Select actions

5 Generate TE2 script

6 Run script successfully

14 Success Criteria

User can rebuild large model:

Time reduction:

>70%
15 Risks
PBIP Format Changes

Mitigation:

Flexible parsing.

Report Binding Complexity

Mitigation:

Start with measures.

Large Models

Mitigation:

Efficient scanning.

16 Future Extensions

Possible:

Fabric integration

XMLA profiling

Automatic rebuild generator

Star schema detection