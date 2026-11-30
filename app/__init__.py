# CogniRetain App Package
import starlette.templating

# Patch Starlette Jinja2Templates.TemplateResponse for cross-version compatibility
_orig_template_response = starlette.templating.Jinja2Templates.TemplateResponse

def _safe_template_response(self, *args, **kwargs):
    if args and isinstance(args[0], str):
        # Called as TemplateResponse("template.html", {"request": request, ...})
        name = args[0]
        context = args[1] if len(args) > 1 else kwargs.pop("context", {})
        request = kwargs.pop("request", None)
        if request is None and isinstance(context, dict):
            request = context.get("request")
        return _orig_template_response(self, request=request, name=name, context=context, **kwargs)
    elif "name" in kwargs and "request" not in kwargs:
        context = kwargs.get("context", {})
        request = context.get("request") if isinstance(context, dict) else None
        return _orig_template_response(self, request=request, **kwargs)
    return _orig_template_response(self, *args, **kwargs)

starlette.templating.Jinja2Templates.TemplateResponse = _safe_template_response
