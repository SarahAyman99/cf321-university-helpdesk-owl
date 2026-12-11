"""Builds helpdesk.owl - Smart University Help Desk (fictional data). Run: python ontology/build_ontology.py"""
from owlready2 import *
onto = get_ontology("http://example.org/helpdesk#")
CD = ConstrainedDatatype
with onto:
    # ---------------- Classes ----------------
    class Ticket(Thing): pass
    class Service(Thing): pass
    class SupportTeam(Thing): pass
    class User(Thing): pass
    class AcademicPeriod(Thing): pass
    AllDisjoint([Ticket, Service, SupportTeam, User, AcademicPeriod])
    class Student(User): pass
    class Instructor(User): pass
    class Staff(User): pass
    AllDisjoint([Student, Instructor, Staff])
    class NonDigitalService(Service): pass            # e.g. paper attendance sheet
    # issue-type taxonomy
    class AccessProblem(Ticket): pass
    class LoginProblem(AccessProblem): pass
    class PasswordResetRequest(AccessProblem): pass
    class ConnectivityProblem(Ticket): pass
    class PerformanceProblem(Ticket): pass
    class ContentProblem(Ticket): pass                # missing grades / final schedule

    # ---------------- Properties ----------------
    class reportedBy(ObjectProperty):   domain=[Ticket];  range=[User]
    class reportedIn(ObjectProperty):   domain=[Ticket];  range=[AcademicPeriod]
    class affectsService(ObjectProperty): domain=[Ticket]; range=[Service]
    class supportedBy(ObjectProperty):  domain=[Service]; range=[SupportTeam]
    class dependsOn(ObjectProperty, TransitiveProperty): domain=[Service]; range=[Service]
    class criticalDuring(ObjectProperty): domain=[Service]; range=[AcademicPeriod]
    class backupTeam(ObjectProperty):   domain=[SupportTeam]; range=[SupportTeam]
    class assignedTo(ObjectProperty):   domain=[Ticket]; range=[SupportTeam]      # INFERRED
    class handlesTicket(ObjectProperty): inverse_property = assignedTo
    class mayInvolveTeam(ObjectProperty): domain=[Ticket]; range=[SupportTeam]    # INFERRED
    class escalationTeam(ObjectProperty): domain=[Ticket]; range=[SupportTeam]    # INFERRED
    assignedTo.property_chain.append(PropertyChain([affectsService, supportedBy]))
    mayInvolveTeam.property_chain.append(PropertyChain([affectsService, dependsOn, supportedBy]))
    escalationTeam.property_chain.append(PropertyChain([assignedTo, backupTeam]))

    class severity(DataProperty, FunctionalProperty):         domain=[Ticket];  range=[int]
    class status(DataProperty, FunctionalProperty):           domain=[Ticket];  range=[str]
    class criticalityLevel(DataProperty, FunctionalProperty): domain=[Service]; range=[int]
    class isDown(DataProperty, FunctionalProperty):           domain=[Service]; range=[bool]
    class unavailable(DataProperty, FunctionalProperty):      domain=[SupportTeam]; range=[bool]

    # ---------------- Individuals (periods first, used in definitions) ----------------
    FinalExams = AcademicPeriod("FinalExamsPeriod"); Grades = AcademicPeriod("GradesReleasePeriod")
    Regular = AcademicPeriod("RegularPeriod")

    # ---------------- Defined classes ----------------
    class CriticalService(Service):
        equivalent_to=[Service & criticalityLevel.some(CD(int, min_inclusive=4))]
    class DownService(Service):
        equivalent_to=[Service & isDown.value(True)]
    class AffectedService(Service):                      # depends (transitively) on a down service
        equivalent_to=[Service & dependsOn.some(DownService)]
    class UnavailableTeam(SupportTeam):
        equivalent_to=[SupportTeam & unavailable.value(True)]
    class CriticalTicket(Ticket):
        equivalent_to=[Ticket & affectsService.some(CriticalService)]
    class UrgentTicket(Ticket):
        equivalent_to=[Ticket & affectsService.some(CriticalService) & severity.some(CD(int, min_inclusive=3))]
    class AssignedTicket(Ticket):
        equivalent_to=[Ticket & assignedTo.some(SupportTeam)]
    class FinalsCriticalTicket(Ticket):
        equivalent_to=[Ticket & reportedIn.value(FinalExams) & affectsService.some(Service & criticalDuring.value(FinalExams))]
    class GradesCriticalTicket(Ticket):
        equivalent_to=[Ticket & reportedIn.value(Grades) & affectsService.some(Service & criticalDuring.value(Grades))]
    class InstructorCriticalTicket(Ticket):
        equivalent_to=[Ticket & reportedBy.some(Instructor) & affectsService.some(CriticalService)]
    class OutageRelatedTicket(Ticket):
        equivalent_to=[Ticket & affectsService.some(DownService | AffectedService)]
    class ManualProcessTicket(Ticket):
        equivalent_to=[Ticket & affectsService.some(NonDigitalService)]
    class EscalatedTicket(Ticket):
        equivalent_to=[Ticket & assignedTo.some(UnavailableTeam)]
    class HighPriorityTicket(Ticket):
        equivalent_to=[UrgentTicket | FinalsCriticalTicket | GradesCriticalTicket | InstructorCriticalTicket | OutageRelatedTicket]

    # ---------------- Sample data (fictional) ----------------
    apps=SupportTeam("ApplicationsTeam"); msg=SupportTeam("MessagingTeam"); ident=SupportTeam("IdentityTeam")
    net=SupportTeam("NetworkTeam"); acad=SupportTeam("AcademicAffairsOffice")
    desk=SupportTeam("ITServiceDesk"); mgmt=SupportTeam("ITManagement")
    for t in (apps,msg,ident,net,acad): t.backupTeam=[desk]
    desk.backupTeam=[mgmt]
    for t in (apps,msg,ident,net,acad,desk,mgmt): t.unavailable=False

    def svc(n, team, lvl, cls=Service):
        s=cls(n); s.supportedBy=[team]; s.criticalityLevel=lvl; s.isDown=False; return s
    campus=svc("CampusNetwork",net,5); wifi=svc("WiFi",net,3); sso=svc("SSO",ident,5)
    lms=svc("LMS",apps,4); sis=svc("SIS_Portal",apps,5); sisapp=svc("SIS_MobileApp",apps,3)
    email=svc("UniversityEmail",msg,4); paper=svc("PaperAttendance",acad,1,NonDigitalService)
    wifi.dependsOn=[campus]; sso.dependsOn=[campus]
    lms.dependsOn=[sso]; sis.dependsOn=[sso]; email.dependsOn=[sso]; sisapp.dependsOn=[sis]
    sis.criticalDuring=[FinalExams, Grades]          # final schedule + grades live on SIS
    lms.criticalDuring=[FinalExams]

    sara=Student("Sara"); omar=Student("Omar"); hala=Instructor("Dr_Hala"); mona=Staff("Mona")
    def tk(n, cls, user, service, sev, period):
        t=cls(n); t.reportedBy=[user]; t.affectsService=[service]; t.severity=sev
        t.reportedIn=[period]; t.status="Open"; return t
    tk("T1_LMS_Login",        LoginProblem,        sara, lms,    2, Regular)
    tk("T2_WiFi_Drops",       ConnectivityProblem, omar, wifi,   4, Regular)
    tk("T3_FinalSchedule",    ContentProblem,      sara, sis,    4, FinalExams)
    tk("T4_GradesUpload",     ContentProblem,      hala, sis,    3, Grades)
    tk("T5_AttendanceSheet",  Ticket,              mona, paper,  2, Regular)
    tk("T6_Email_Password",   PasswordResetRequest,omar, email,  2, Regular)
    tk("T7_SISApp_Crash",     PerformanceProblem,  sara, sisapp, 3, Regular)
onto.save(file="ontology/helpdesk.owl", format="rdfxml")
print("saved")
