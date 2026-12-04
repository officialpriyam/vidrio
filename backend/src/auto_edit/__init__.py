"""Auto Edit (beta): an optional post-render pass that adds music. Off unless ``AUTO_EDIT_BETA`` is enabled.

Planning (``planner``) and rendering (``renderer``) are separate; ``service`` is the only module that touches the
clip, and it never raises. Import submodules directly: this package re-exports nothing.
"""
