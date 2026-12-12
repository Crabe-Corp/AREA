import importlib
import pkgutil
from abc import ABC, abstractmethod
from collections.abc import Sequence
from functools import lru_cache
from typing import Any, Literal

from src.engine.catalog import (
    SERVICE_CATALOG,
    SERVICE_DEFINITIONS,
    ActionDefinition,
    ReactionDefinition,
    ServiceDefinition,
)
from src.schemas.about import ActionItem, ReactionItem, ServiceItem


class BaseTrigger(ABC):
    """Pluggable trigger node contract (Action) for an AREA service connector."""

    name: str
    description: str
    output_keys: frozenset[str] = frozenset()
    required_params: frozenset[str] = frozenset()
    trigger_types: tuple[Literal["poll", "webhook"], ...] = ("poll",)
    sample_payload: dict[str, Any] = {}
    param_schema: dict[str, Any] = {}

    def to_definition(self) -> ActionDefinition:
        """Convert this trigger plugin into a catalog ActionDefinition."""
        return ActionDefinition(
            name=self.name,
            description=self.description,
            output_keys=frozenset(self.output_keys),
            required_params=frozenset(self.required_params),
            trigger_types=self.trigger_types,
            sample_payload=dict(self.sample_payload),
        )

    async def poll(
        self,
        *,
        credentials: dict[str, Any],
        config: dict[str, Any],
        cursor: str | None = None,
        last_event_hash: str | None = None,
    ) -> dict[str, Any]:
        """Poll this trigger for new events. Override for in-process connectors."""
        raise NotImplementedError(f"Trigger '{self.name}' does not implement in-process polling.")


class BaseReaction(ABC):
    """Pluggable reaction node contract (REAction) for an AREA service connector."""

    name: str
    description: str
    output_keys: frozenset[str] = frozenset()
    required_params: frozenset[str] = frozenset()
    sample_output: dict[str, Any] = {}
    param_schema: dict[str, Any] = {}

    def to_definition(self) -> ReactionDefinition:
        """Convert this reaction plugin into a catalog ReactionDefinition."""
        return ReactionDefinition(
            name=self.name,
            description=self.description,
            output_keys=frozenset(self.output_keys),
            required_params=frozenset(self.required_params),
            sample_output=dict(self.sample_output),
        )

    @abstractmethod
    async def execute(
        self,
        *,
        credentials: dict[str, Any],
        config: dict[str, Any],
        timeout_sec: float | None = None,
    ) -> dict[str, Any]:
        """Execute this reaction with user credentials and interpolated config."""


class BaseService(ABC):
    """Pluggable service connector contract encapsulating triggers and reactions."""

    name: str
    display_name: str
    auth_type: Literal["oauth2", "api_key", "none"] = "none"
    execution_mode: Literal["microservice", "internal"] = "internal"
    required_scopes: frozenset[str] = frozenset()
    base_url: str | None = None
    triggers: Sequence[BaseTrigger] = ()
    reactions: Sequence[BaseReaction] = ()

    def _trigger_map(self) -> dict[str, BaseTrigger]:
        return {trigger.name: trigger for trigger in self.triggers}

    def _reaction_map(self) -> dict[str, BaseReaction]:
        return {reaction.name: reaction for reaction in self.reactions}

    def to_definition(self) -> ServiceDefinition:
        """Build a ServiceDefinition for the workflow validator, preflight, and runner."""
        return ServiceDefinition(
            name=self.name,
            display_name=self.display_name,
            auth_type=self.auth_type,
            execution_mode=self.execution_mode,
            required_scopes=frozenset(self.required_scopes),
            actions={t.name: t.to_definition() for t in self.triggers},
            reactions={r.name: r.to_definition() for r in self.reactions},
        )

    def to_about_item(self) -> ServiceItem:
        """Build a /about.json ServiceItem directly from this service's triggers and reactions."""
        return ServiceItem(
            name=self.name,
            actions=[ActionItem(name=t.name, description=t.description) for t in self.triggers],
            reactions=[ReactionItem(name=r.name, description=r.description) for r in self.reactions],
        )

    async def verify_credentials(self, credentials: dict[str, Any]) -> dict[str, Any]:
        """Verify user credentials for this service (override for custom validation)."""
        if self.auth_type == "none":
            return {"valid": True}
        return {"valid": bool(credentials)}

    async def poll_action(
        self,
        action_name: str,
        *,
        credentials: dict[str, Any],
        config: dict[str, Any],
        cursor: str | None = None,
        last_event_hash: str | None = None,
    ) -> dict[str, Any]:
        """Dispatch an in-process poll call to the matching BaseTrigger."""
        trigger = self._trigger_map().get(action_name)
        if trigger is None:
            raise KeyError(f"Unknown trigger '{action_name}' on service '{self.name}'.")
        return await trigger.poll(
            credentials=credentials,
            config=config,
            cursor=cursor,
            last_event_hash=last_event_hash,
        )

    async def execute_reaction(
        self,
        reaction_name: str,
        *,
        credentials: dict[str, Any],
        config: dict[str, Any],
        timeout_sec: float | None = None,
    ) -> dict[str, Any]:
        """Dispatch an in-process reaction call to the matching BaseReaction."""
        reaction = self._reaction_map().get(reaction_name)
        if reaction is None:
            raise KeyError(f"Unknown reaction '{reaction_name}' on service '{self.name}'.")
        return await reaction.execute(
            credentials=credentials,
            config=config,
            timeout_sec=timeout_sec,
        )


def _definition_to_about_item(defn: ServiceDefinition) -> ServiceItem:
    return ServiceItem(
        name=defn.name,
        actions=[ActionItem(name=act.name, description=act.description) for act in defn.actions.values()],
        reactions=[ReactionItem(name=react.name, description=react.description) for react in defn.reactions.values()],
    )


def _sync_global_catalog(defn: ServiceDefinition) -> None:
    """Keep legacy SERVICE_DEFINITIONS and SERVICE_CATALOG synchronized with the registry."""
    SERVICE_DEFINITIONS[defn.name] = defn
    SERVICE_CATALOG[defn.name] = {
        "actions": {act.name: set(act.output_keys) for act in defn.actions.values()},
        "reactions": set(defn.reactions.keys()),
        "reaction_outputs": {react.name: set(react.output_keys) for react in defn.reactions.values()},
    }


class ServiceRegistry:
    """Central registry for pluggable AREA services (in-process plugins and microservices)."""

    def __init__(
        self,
        *,
        seed_defaults: bool = True,
        sync_global: bool = True,
    ) -> None:
        self._definitions: dict[str, ServiceDefinition] = {}
        self._plugins: dict[str, BaseService] = {}
        self._service_urls: dict[str, str] = {}
        self._sync_global = sync_global
        if seed_defaults:
            for name, defn in SERVICE_DEFINITIONS.items():
                self._definitions[name] = defn

    def register(
        self,
        service: BaseService | ServiceDefinition,
        *,
        base_url: str | None = None,
        replace: bool = True,
    ) -> ServiceDefinition:
        """Register a BaseService plugin or ServiceDefinition into the registry."""
        if isinstance(service, BaseService):
            defn = service.to_definition()
            plugin: BaseService | None = service
            effective_url = base_url if base_url is not None else service.base_url
        else:
            defn = service
            plugin = None
            effective_url = base_url

        if not replace and defn.name in self._definitions:
            raise ValueError(f"Service '{defn.name}' is already registered.")

        self._definitions[defn.name] = defn
        if plugin is not None:
            self._plugins[defn.name] = plugin
        if effective_url:
            self._service_urls[defn.name] = effective_url.rstrip("/")
        if self._sync_global:
            _sync_global_catalog(defn)
        return defn

    def unregister(self, name: str) -> None:
        """Remove a service from the registry (and global catalog if synced)."""
        self._definitions.pop(name, None)
        self._plugins.pop(name, None)
        self._service_urls.pop(name, None)
        if self._sync_global:
            SERVICE_DEFINITIONS.pop(name, None)
            SERVICE_CATALOG.pop(name, None)

    def get(self, name: str) -> ServiceDefinition | None:
        """Return the ServiceDefinition for `name`, or None."""
        return self._definitions.get(name)

    def get_plugin(self, name: str) -> BaseService | None:
        """Return the in-process BaseService plugin for `name`, if registered."""
        return self._plugins.get(name)

    def list_definitions(self) -> dict[str, ServiceDefinition]:
        """Return a shallow copy of all registered ServiceDefinitions."""
        return dict(self._definitions)

    def list_microservice_urls(self) -> dict[str, str]:
        """Return configured microservice base URLs keyed by service name."""
        return dict(self._service_urls)

    def to_about_items(self) -> list[ServiceItem]:
        """Build /about.json ServiceItem entries for every registered service."""
        return [_definition_to_about_item(defn) for defn in self._definitions.values()]

    def discover_connectors(self, package_name: str = "src.connectors") -> list[str]:
        """Auto-discover connector modules in `package_name`.

        Each submodule may expose either:
        - `register(registry: ServiceRegistry) -> None`
        - `SERVICE: BaseService` (or a `get_service()` factory)
        """
        discovered: list[str] = []
        try:
            pkg = importlib.import_module(package_name)
        except ImportError:
            return discovered

        pkg_path = getattr(pkg, "__path__", None)
        if pkg_path is None:
            return discovered

        for module_info in pkgutil.iter_modules(pkg_path):
            if module_info.name.startswith("_"):
                continue
            mod = importlib.import_module(f"{package_name}.{module_info.name}")
            if callable(getattr(mod, "register", None)):
                mod.register(self)
                discovered.append(module_info.name)
            elif isinstance(getattr(mod, "SERVICE", None), BaseService):
                self.register(mod.SERVICE)
                discovered.append(mod.SERVICE.name)
            elif callable(getattr(mod, "get_service", None)):
                svc = mod.get_service()
                if isinstance(svc, BaseService):
                    self.register(svc)
                    discovered.append(svc.name)
        return discovered


@lru_cache
def get_service_registry() -> ServiceRegistry:
    """Return the singleton ServiceRegistry pre-seeded with built-in services."""
    registry = ServiceRegistry(seed_defaults=True, sync_global=True)
    registry.discover_connectors()
    return registry
