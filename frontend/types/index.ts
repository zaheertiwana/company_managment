export type UserRole = "ADMIN" | "HR" | "MANAGER" | "EMPLOYEE" | "INTERN";

export interface CurrentUser {
  id: string;
  email: string;
  role: UserRole;
  employee_id: string | null;
  is_super_admin: boolean;
}

export type EmploymentStatus = "ACTIVE" | "INACTIVE" | "ON_LEAVE" | "TERMINATED";

export interface Employee {
  id: string;
  employee_code: string;
  full_name: string;
  photo_url: string | null;
  phone: string | null;
  designation: string | null;
  department_id: string | null;
  manager_id: string | null;
  skills: string[] | null;
  joining_date: string | null;
  employment_status: EmploymentStatus;
  bio: string | null;
  is_super_admin: boolean;
  created_at: string;
  updated_at: string;
}

export type ClientStatus = "ACTIVE" | "INACTIVE" | "PROSPECT";

export interface Client {
  id: string;
  name: string;
  company: string | null;
  industry: string | null;
  email: string | null;
  phone: string | null;
  website: string | null;
  country: string | null;
  address: string | null;
  description: string | null;
  status: ClientStatus;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export type ServiceCategory = "AI" | "AUTOMATION" | "DEVELOPMENT" | "DESIGN" | "MARKETING" | "CONSULTING";
export type ServiceStatus = "ACTIVE" | "INACTIVE";

export interface Service {
  id: string;
  name: string;
  slug: string;
  description: string | null;
  category: ServiceCategory;
  technologies: string[] | null;
  pricing: number | null;
  status: ServiceStatus;
  is_public: boolean;
  created_at: string;
  updated_at: string;
}

export type Priority = "LOW" | "MEDIUM" | "HIGH" | "URGENT";
export type ProjectStatus = "UPCOMING" | "PLANNING" | "IN_PROGRESS" | "ON_HOLD" | "COMPLETED" | "CANCELLED";

export interface Project {
  id: string;
  name: string;
  slug: string;
  client_id: string | null;
  description: string | null;
  project_type: string | null;
  start_date: string | null;
  expected_end_date: string | null;
  actual_end_date: string | null;
  budget: number | null;
  priority: Priority;
  status: ProjectStatus;
  manager_id: string | null;
  technologies: string[] | null;
  requirements: string | null;
  notes: string | null;
  is_public: boolean;
  /** Average of milestone progress percentages (0 when there are no milestones). */
  progress_percentage: number;
  created_at: string;
  updated_at: string;
}

export interface ProjectMember {
  id: string;
  employee_id: string;
  role_on_project: string | null;
  joined_at: string;
  left_at: string | null;
}

export interface ProjectTimelineEvent {
  id: string;
  event_type: string;
  title: string;
  description: string | null;
  event_date: string;
}

export interface ProjectHistory {
  project: Project;
  members: ProjectMember[];
  service_ids: string[];
  timeline: ProjectTimelineEvent[];
}

export type AttendanceStatus = "PRESENT" | "LATE" | "ABSENT" | "HALF_DAY" | "LEAVE";

export interface Attendance {
  id: string;
  employee_id: string;
  work_date: string;
  check_in_time: string | null;
  check_out_time: string | null;
  total_minutes: number | null;
  /** Minutes short of the 7-hour shift; null when complete or not checked out. */
  skipped_minutes: number | null;
  status: AttendanceStatus;
  notes: string | null;
}

export type DailyWorkStatus = "IN_PROGRESS" | "COMPLETED" | "BLOCKED";

export interface DailyWorkUpdate {
  id: string;
  employee_id: string;
  project_id: string | null;
  task_id: string | null;
  work_date: string;
  description: string;
  hours_worked: number;
  status: DailyWorkStatus;
  progress_percentage: number | null;
  blockers: string | null;
  notes: string | null;
  created_at: string;
}

export interface Document {
  id: string;
  file_name: string;
  file_type: string;
  file_url: string;
  uploaded_by: string;
  entity_type: string;
  entity_id: string;
  is_public: boolean;
  created_at: string;
}

export type LeaveType = "CASUAL" | "SICK" | "ANNUAL" | "UNPAID" | "OTHER";
export type LeaveStatus = "PENDING" | "APPROVED" | "REJECTED" | "CANCELLED";

export interface LeaveRequest {
  id: string;
  employee_id: string;
  leave_type: LeaveType;
  start_date: string;
  end_date: string;
  reason: string | null;
  status: LeaveStatus;
  reviewed_by: string | null;
  reviewed_at: string | null;
  created_at: string;
}

export interface AppNotification {
  id: string;
  type: string;
  title: string;
  message: string | null;
  is_read: boolean;
  entity_type: string | null;
  entity_id: string | null;
  created_at: string;
}

export interface CompanyReport {
  total_employees: number;
  active_employees: number;
  total_projects: number;
  active_projects: number;
  completed_projects: number;
  upcoming_projects: number;
  total_clients: number;
  total_services: number;
  present_today: number;
}

export interface EmployeeReport {
  employee_id: string;
  full_name: string;
  project_count: number;
  total_hours_logged: number;
  attendance_present: number;
  attendance_absent: number;
  attendance_half_day: number;
}

export interface MonthlyAttendanceRow {
  employee_id: string;
  employee_code: string;
  full_name: string;
  presents: number;
  absents: number;
  short_by_minutes: number;
}

export interface MonthlyAttendanceReport {
  year: number;
  month: number;
  rows: MonthlyAttendanceRow[];
}

export interface WorkReportEntry {
  id: string;
  employee_id: string;
  employee_code: string;
  full_name: string;
  work_date: string;
  description: string;
}

export interface WorkReport {
  date_from: string;
  date_to: string;
  entries: WorkReportEntry[];
}

export interface AuditLogEntry {
  id: string;
  user_id: string | null;
  action: string;
  entity_type: string;
  entity_id: string;
  old_value: Record<string, unknown> | null;
  new_value: Record<string, unknown> | null;
  created_at: string;
}

export interface PublicService {
  id: string;
  name: string;
  slug: string;
  description: string | null;
  category: ServiceCategory;
  technologies: string[] | null;
}

export interface PublicProject {
  id: string;
  name: string;
  slug: string;
  description: string | null;
  project_type: string | null;
  client_company: string | null;
  client_industry: string | null;
  technologies: string[] | null;
  services: string[];
  status: ProjectStatus;
  start_date: string | null;
  end_date: string | null;
  duration_days: number | null;
  screenshots: string[];
}

export interface PublicTeamMember {
  full_name: string;
  designation: string | null;
  photo_url: string | null;
  bio: string | null;
}

export interface PublicStats {
  completed_projects: number;
  active_clients: number;
  services_offered: number;
  team_size: number;
}

export interface Department {
  id: string;
  name: string;
  description: string | null;
}

export interface UserAccount {
  id: string;
  email: string;
  role: UserRole;
  is_active: boolean;
  is_super_admin: boolean;
  last_login_at: string | null;
  failed_login_attempts: number;
  is_locked: boolean;
}

export interface MeetingNote {
  id: string;
  project_id: string | null;
  title: string;
  meeting_date: string;
  attendee_ids: string[];
  attendees: string | null;
  notes: string;
  created_by: string;
  created_at: string;
  updated_at: string;
}

export interface ContactMessage {
  id: string;
  name: string;
  email: string;
  subject: string | null;
  message: string;
  is_read: boolean;
  created_at: string;
}

export type TaskStatus = "TODO" | "IN_PROGRESS" | "REVIEW" | "BLOCKED" | "COMPLETED" | "CANCELLED";

export interface Task {
  id: string;
  project_id: string;
  title: string;
  description: string | null;
  assigned_to: string | null;
  assignee_ids: string[];
  milestone_id: string | null;
  created_by: string;
  priority: Priority;
  status: TaskStatus;
  start_date: string | null;
  due_date: string | null;
  completed_date: string | null;
  estimated_hours: number | null;
  actual_hours: number | null;
  created_at: string;
  updated_at: string;
}

export type MilestoneStatus = "NOT_STARTED" | "IN_PROGRESS" | "COMPLETED";

export interface Milestone {
  id: string;
  project_id: string;
  title: string;
  description: string | null;
  sequence: number;
  due_date: string | null;
  created_by: string;
  status: MilestoneStatus;
  progress_percentage: number;
  created_at: string;
  updated_at: string;
}

export interface DirectoryEntry {
  user_id: string;
  employee_id: string | null;
  full_name: string;
  email: string;
  designation: string | null;
  photo_url: string | null;
}

export interface Conversation {
  user_id: string;
  employee_id: string | null;
  full_name: string;
  email: string;
  designation: string | null;
  photo_url: string | null;
  last_message: string;
  last_message_at: string;
  last_message_from_me: boolean;
  unread_count: number;
}

export interface Message {
  id: string;
  sender_id: string;
  recipient_id: string;
  body: string;
  created_at: string;
  read_at: string | null;
}
