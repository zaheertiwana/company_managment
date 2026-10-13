"""Central role/permission matrix (see ARCHITECTURE.md section 6).

Each (resource, action) maps to the *scope* each role is allowed:
  "all"  -> every record
  "team" -> records belonging to the manager's/HR's team (resolved in the service layer)
  "own"  -> only records owned by / assigned to the current employee
  "none" -> not permitted

`require_permission` only decides the *coarse* role check and hands the resolved scope
to the route/service, which is responsible for applying "team"/"own" row-level filtering
using the current employee's id.
"""

from enum import Enum

from fastapi import Depends, HTTPException, status

from app.auth.deps import CurrentUser, get_current_user
from app.models.enums import UserRole


class Scope(str, Enum):
    ALL = "all"
    TEAM = "team"
    OWN = "own"
    NONE = "none"


# resource -> action -> role -> scope
PERMISSION_MATRIX: dict[str, dict[str, dict[UserRole, Scope]]] = {
    "departments": {
        "read": {
            UserRole.ADMIN: Scope.ALL, UserRole.HR: Scope.ALL, UserRole.MANAGER: Scope.ALL,
            UserRole.EMPLOYEE: Scope.ALL, UserRole.INTERN: Scope.ALL,
        },
        "write": {UserRole.ADMIN: Scope.ALL, UserRole.HR: Scope.ALL},
    },
    "users": {
        "read": {UserRole.ADMIN: Scope.ALL},
        "write": {UserRole.ADMIN: Scope.ALL},
    },
    "employees": {
        "read": {
            UserRole.ADMIN: Scope.ALL, UserRole.HR: Scope.ALL, UserRole.MANAGER: Scope.TEAM,
            UserRole.EMPLOYEE: Scope.OWN, UserRole.INTERN: Scope.OWN,
        },
        "write": {UserRole.ADMIN: Scope.ALL, UserRole.HR: Scope.ALL},
    },
    "projects": {
        "read": {
            UserRole.ADMIN: Scope.ALL, UserRole.HR: Scope.ALL, UserRole.MANAGER: Scope.OWN,
            UserRole.EMPLOYEE: Scope.OWN, UserRole.INTERN: Scope.OWN,
        },
        "write": {UserRole.ADMIN: Scope.ALL, UserRole.HR: Scope.ALL, UserRole.MANAGER: Scope.OWN},
    },
    "clients": {
        "read": {UserRole.ADMIN: Scope.ALL, UserRole.HR: Scope.ALL, UserRole.MANAGER: Scope.ALL},
        "write": {UserRole.ADMIN: Scope.ALL},
    },
    "services": {
        "read": {
            UserRole.ADMIN: Scope.ALL, UserRole.HR: Scope.ALL, UserRole.MANAGER: Scope.ALL,
            UserRole.EMPLOYEE: Scope.ALL, UserRole.INTERN: Scope.ALL,
        },
        "write": {UserRole.ADMIN: Scope.ALL},
    },
    "tasks": {
        "read": {
            UserRole.ADMIN: Scope.ALL, UserRole.HR: Scope.ALL, UserRole.MANAGER: Scope.OWN,
            UserRole.EMPLOYEE: Scope.OWN, UserRole.INTERN: Scope.OWN,
        },
        "write": {UserRole.ADMIN: Scope.ALL, UserRole.HR: Scope.ALL, UserRole.MANAGER: Scope.OWN},
        "update_own_status": {UserRole.EMPLOYEE: Scope.OWN, UserRole.INTERN: Scope.OWN},
    },
    "daily_work": {
        "read": {
            UserRole.ADMIN: Scope.ALL, UserRole.HR: Scope.ALL, UserRole.MANAGER: Scope.TEAM,
            UserRole.EMPLOYEE: Scope.OWN, UserRole.INTERN: Scope.OWN,
        },
        "write": {
            UserRole.ADMIN: Scope.ALL, UserRole.HR: Scope.ALL,
            UserRole.EMPLOYEE: Scope.OWN, UserRole.INTERN: Scope.OWN,
        },
    },
    "attendance": {
        "read": {
            UserRole.ADMIN: Scope.ALL, UserRole.HR: Scope.ALL, UserRole.MANAGER: Scope.TEAM,
            UserRole.EMPLOYEE: Scope.OWN, UserRole.INTERN: Scope.OWN,
        },
        # HR can see everyone's attendance but, like any other employee, can only
        # check itself in/out and cannot mark or correct other people's records.
        "write": {
            UserRole.ADMIN: Scope.ALL, UserRole.HR: Scope.OWN,
            UserRole.EMPLOYEE: Scope.OWN, UserRole.INTERN: Scope.OWN,
        },
    },
    "leave_requests": {
        "read": {
            UserRole.ADMIN: Scope.ALL, UserRole.HR: Scope.ALL, UserRole.MANAGER: Scope.TEAM,
            UserRole.EMPLOYEE: Scope.OWN, UserRole.INTERN: Scope.OWN,
        },
        "write": {UserRole.EMPLOYEE: Scope.OWN, UserRole.INTERN: Scope.OWN},
        "review": {UserRole.ADMIN: Scope.ALL, UserRole.HR: Scope.ALL, UserRole.MANAGER: Scope.TEAM},
    },
    "documents": {
        "read": {
            UserRole.ADMIN: Scope.ALL, UserRole.HR: Scope.ALL, UserRole.MANAGER: Scope.TEAM,
            UserRole.EMPLOYEE: Scope.OWN, UserRole.INTERN: Scope.OWN,
        },
        "write": {
            UserRole.ADMIN: Scope.ALL, UserRole.HR: Scope.ALL, UserRole.MANAGER: Scope.OWN,
            UserRole.EMPLOYEE: Scope.OWN, UserRole.INTERN: Scope.OWN,
        },
    },
    "audit_logs": {"read": {UserRole.ADMIN: Scope.ALL}},
    "reports": {
        "read": {
            UserRole.ADMIN: Scope.ALL, UserRole.HR: Scope.ALL, UserRole.MANAGER: Scope.TEAM,
            UserRole.EMPLOYEE: Scope.OWN, UserRole.INTERN: Scope.OWN,
        }
    },
    "public_portfolio": {"write": {UserRole.ADMIN: Scope.ALL}},
    "meeting_notes": {
        "read": {UserRole.ADMIN: Scope.ALL, UserRole.HR: Scope.ALL, UserRole.MANAGER: Scope.TEAM},
        "write": {UserRole.ADMIN: Scope.ALL, UserRole.HR: Scope.ALL, UserRole.MANAGER: Scope.OWN},
    },
    "milestones": {
        "read": {
            UserRole.ADMIN: Scope.ALL, UserRole.HR: Scope.ALL, UserRole.MANAGER: Scope.OWN,
            UserRole.EMPLOYEE: Scope.OWN, UserRole.INTERN: Scope.OWN,
        },
        "write": {UserRole.ADMIN: Scope.ALL, UserRole.HR: Scope.ALL, UserRole.MANAGER: Scope.OWN},
    },
    "settings": {"write": {UserRole.ADMIN: Scope.ALL}},
}


def resolve_scope(role: UserRole, resource: str, action: str) -> Scope:
    return PERMISSION_MATRIX.get(resource, {}).get(action, {}).get(role, Scope.NONE)


def require_permission(resource: str, action: str):
    def dependency(current_user: CurrentUser = Depends(get_current_user)) -> Scope:
        scope = resolve_scope(current_user.role, resource, action)
        if scope == Scope.NONE:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role {current_user.role} may not {action} {resource}",
            )
        return scope

    return dependency
