from django.conf import settings


def current_state_lending_enabled(workspace):
    return (
        settings.CURRENT_STATE_LENDING_ENABLED
        and workspace is not None
        and workspace.slug in settings.CURRENT_STATE_LENDING_WORKSPACE_SLUGS
    )
