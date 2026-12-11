# Smart University Help Desk – OWL Reasoning Project (CF321)
**Team:**
- Sarah Mohamed Ayman – 24030300
- Mennatallah Mohamed Mahdi – 24030258
- Abdelrahman Sameh Meryt – 24030187

**Reasoner:** HermiT (Protégé) / owlready2 + HermiT (app)

## Problem definition
- **Intended users:** students, instructors and staff who report IT problems, and the university support teams who handle them.
- **Knowledge needed:** services and their criticality, which team supports each service, which services depend on others, academic periods (finals / grades release), user types, team availability.
- **Questions the system answers:**
  1. Which team is responsible for this ticket?
  2. Is this ticket high priority (critical service + severity, finals/grades period, instructor, outage)?
  3. If a service goes down, which other services and tickets are affected?
  4. Which teams may be involved in the root cause?
  5. Is the responsible team unavailable, and who should the ticket escalate to?
  6. Is this a manual/paper process (e.g. attendance) that no digital service covers?

## Idea (modeled on our university: LMS, University Email, SIS web + mobile app, paper-based attendance)
Students/instructors report problems about a service. The reasoner infers **(1) the responsible team, (2) ticket priority** (severity, exam/grades period, instructor, outage), **(3) outage impact** across dependent services (Network → SSO → LMS/SIS/Email → SIS app), **(4) automatic escalation** when a team is unavailable, and flags **manual/paper processes**. A Flask app uses these inferred results to assign and prioritise tickets (**creativity bonus**). Data is fictional.

## Ontology (`ontology/helpdesk.owl`)
- Classes: `Ticket` (`AccessProblem`⊃`LoginProblem`,`PasswordResetRequest`; `ConnectivityProblem`; `PerformanceProblem`; `ContentProblem`), `Service` (`NonDigitalService`), `SupportTeam`, `User` (`Student`,`Instructor`,`Staff`), `AcademicPeriod`; all top classes disjoint.
- Object properties: `reportedBy`, `reportedIn`, `affectsService`, `supportedBy`, `dependsOn` (**transitive**), `criticalDuring`, `backupTeam`, and inferred `assignedTo`, `mayInvolveTeam`, `escalationTeam`, `handlesTicket` (inverse).
- Data properties: `severity`, `criticalityLevel`, `status`, `isDown`, `unavailable`.
- **Property chains:** `affectsService∘supportedBy→assignedTo` · `affectsService∘dependsOn∘supportedBy→mayInvolveTeam` · `assignedTo∘backupTeam→escalationTeam`.
- **Defined classes:** `CriticalService` (level≥4), `DownService`, `AffectedService` (dependsOn some DownService), `UnavailableTeam`, `CriticalTicket`, `UrgentTicket`, `FinalsCriticalTicket`, `GradesCriticalTicket`, `InstructorCriticalTicket`, `OutageRelatedTicket`, `ManualProcessTicket`, `EscalatedTicket`, `HighPriorityTicket` (union of the priority classes).
- Sample data: 8 services, 7 teams, 4 users, 3 periods, 7 tickets.

## Run
1. Protégé → open `ontology/helpdesk.owl` → Reasoner → HermiT → Start reasoner. Select `T1_LMS_Login` → `assignedTo ApplicationsTeam` shown in yellow (inferred). Use DL Query with `queries/queries.md`.
2. CLI (needs Java): `pip install -r requirements.txt` → `python ontology/build_ontology.py` · `python ontology/run_reasoner.py` · `python tests/run_tests.py` · `python queries/run_sparql.py`
3. App: `python app/app.py` → http://127.0.0.1:5000 (state saved to `app/data.json`)

## Worked inference
Facts: `T1 affectsService LMS`, `LMS supportedBy ApplicationsTeam` + chain axiom ⇒ `T1 assignedTo ApplicationsTeam`.
Change fact: `CampusNetwork isDown true` ⇒ SSO, WiFi (direct) and LMS, SIS, Email, SIS app (via transitive `dependsOn`) become `AffectedService` ⇒ their tickets become `OutageRelatedTicket` ⇒ `HighPriorityTicket`.

## Test cases (14/14 PASS – `tests/run_tests.py`)
| ID | Input | Expected | Actual |
|----|-------|----------|--------|
| TC1 | T1→LMS, LMS supportedBy Applications | assignedTo ApplicationsTeam | same |
| TC2 | T1 is LoginProblem | AccessProblem | same |
| TC3 | SIS lvl5/sev4 vs LMS lvl4/sev2 | T3 Urgent; T1 Critical not Urgent | same |
| TC4 | T3 in FinalExams on SIS; T7 regular | T3 FinalsCritical; T7 not High | same |
| TC5 | Paper attendance ticket | ManualProcess → AcademicAffairsOffice | same |
| TC6 | LMS→SSO→CampusNetwork | mayInvolve Identity+Network | same |
| TC7 | Instructor reports on critical service | InstructorCritical | same |
| TC8 | **change** CampusNetwork isDown=true | 6 services AffectedService | same |
| TC9 | …same change | T1 OutageRelated+High; paper T5 unaffected | same |
| TC10 | **change** T1 service LMS→WiFi | NetworkTeam | same |
| TC11 | **change** ApplicationsTeam unavailable | T1 Escalated → ITServiceDesk | same |
| TC12 | **change** T3 period Finals→Regular | not FinalsCritical, still Urgent | same |
| TC13 | **change** T1 reporter → instructor | HighPriority | same |
| TC14 | Individual that is Service+SupportTeam | inconsistent | inconsistent |

## App workflow (bonus)
Gen-Z themed UI with a live **dependency map** (SVG) coloured by reasoner output: red = DownService, orange = AffectedService, green = ok. Set period → submit ticket → app asserts facts → HermiT → team, priority, notes read from reasoner → ticket assigned & status tracked. Demo buttons: *Break/Fix a service*, *team offline toggle*, *swap service owner* → reasoner reruns and tickets re-route / re-prioritise live.
