"""Program, Tenant, and Workspace models."""


from pydantic import BaseModel, Field


class Workspace(BaseModel):
    """Workspace within a tenant."""

    id: str = Field(..., description="Unique workspace identifier")
    name: str = Field(..., description="Human-readable workspace name")

    def __hash__(self) -> int:
        return hash(self.id)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Workspace):
            return NotImplemented
        return self.id == other.id


class Tenant(BaseModel):
    """Tenant containing multiple workspaces."""

    id: str = Field(..., description="Unique tenant identifier")
    name: str = Field(..., description="Human-readable tenant name")
    workspaces: list[Workspace] = Field(default_factory=list, description="Workspaces in this tenant")

    def get_workspace(self, workspace_id: str) -> Workspace | None:
        """Get workspace by ID."""
        for ws in self.workspaces:
            if ws.id == workspace_id:
                return ws
        return None

    def workspace_ids(self) -> list[str]:
        """Get list of workspace IDs."""
        return [ws.id for ws in self.workspaces]

    def __hash__(self) -> int:
        return hash(self.id)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Tenant):
            return NotImplemented
        return self.id == other.id


class Program(BaseModel):
    """Program grouping multiple tenants and workspaces."""

    id: str = Field(..., description="Unique program identifier")
    name: str = Field(..., description="Human-readable program name")
    description: str | None = Field(None, description="Program description")
    tenants: list[Tenant] = Field(default_factory=list, description="Tenants in this program")

    def get_tenant(self, tenant_id: str) -> Tenant | None:
        """Get tenant by ID."""
        for tenant in self.tenants:
            if tenant.id == tenant_id:
                return tenant
        return None

    def get_workspace(self, workspace_id: str) -> Workspace | None:
        """Get workspace by ID across all tenants."""
        for tenant in self.tenants:
            ws = tenant.get_workspace(workspace_id)
            if ws:
                return ws
        return None

    def all_workspace_ids(self) -> list[str]:
        """Get all workspace IDs in this program."""
        result = []
        for tenant in self.tenants:
            result.extend(tenant.workspace_ids())
        return result

    def all_tenant_ids(self) -> list[str]:
        """Get all tenant IDs in this program."""
        return [t.id for t in self.tenants]

    def workspace_count(self) -> int:
        """Total number of workspaces in this program."""
        return sum(len(t.workspaces) for t in self.tenants)

    def __hash__(self) -> int:
        return hash(self.id)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Program):
            return NotImplemented
        return self.id == other.id
