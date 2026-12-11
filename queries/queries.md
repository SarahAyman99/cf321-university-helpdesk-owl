# Queries (Protégé → Reasoner → HermiT → Start reasoner → "DL Query" tab, tick *Individuals*)
| # | Query | What it answers | Expected (default data) |
|---|-------|-----------------|-------------------------|
| Q1 | `Ticket and assignedTo value ApplicationsTeam` | Tickets owned by Applications team | T1, T3, T4, T7 |
| Q2 | `HighPriorityTicket` | Tickets that must be handled first | T3_FinalSchedule, T4_GradesUpload |
| Q3 | `UrgentTicket` | Critical service AND severity ≥ 3 | T3, T4 |
| Q4 | `CriticalTicket and not UrgentTicket` | Critical service but low severity | T1, T6 |
| Q5 | `FinalsCriticalTicket` | Final-exam-period tickets on finals-critical services | T3 |
| Q6 | `ManualProcessTicket` | Tickets about paper-based processes | T5_AttendanceSheet |
| Q7 | `AccessProblem` | Login + password problems (subclass reasoning) | T1, T6 |
| Q8 | `CriticalService` | Services with level ≥ 4 | CampusNetwork, LMS, SIS_Portal, SSO, UniversityEmail |
| Q9 | `AffectedService` | Services hit by an outage (empty until you set `isDown true` on e.g. CampusNetwork) | none → LMS, SIS_Portal, SSO, Email, WiFi, SIS_MobileApp |
| Q10 | `OutageRelatedTicket` | Tickets probably caused by an outage | none → T1,T2,T3,T4,T6,T7 after outage |
| Q11 | `EscalatedTicket` | Tickets whose team is unavailable (set `unavailable true` on a team) | none → that team's tickets |

## SPARQL
Q12 – team per ticket (inferred triples):
```
PREFIX : <http://example.org/helpdesk#>
SELECT ?ticket ?team WHERE { ?ticket :assignedTo ?team }
```
Q13 – teams that might be involved through dependencies (inferred by the 3-step chain):
```
PREFIX : <http://example.org/helpdesk#>
SELECT ?ticket ?team WHERE { ?ticket :mayInvolveTeam ?team }
```
