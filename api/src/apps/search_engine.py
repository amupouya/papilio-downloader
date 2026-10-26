"""Independent, private metadata search composition root."""

from aiohttp import web
from dishka import Provider, Scope, from_context, make_async_container, provide

from src.config.settings import Runtime, load_settings
from src.modules.sources.infra.search_http import SearchGateway
from src.modules.sources.infra.search_process import SearchProcess


class SearchProvider(Provider):
    scope = Scope.APP
    runtime = from_context(Runtime)
    process = provide(SearchProcess)
    gateway = provide(SearchGateway)


async def compose(config: Runtime):
    container = make_async_container(
        SearchProvider(), context={Runtime: config}
    )
    gateway = await container.get(SearchGateway)
    process = await container.get(SearchProcess)
    await process.warm()

    async def close(app):
        await process.close()
        await container.close()

    gateway.app.on_cleanup.append(close)
    return gateway.app


def main():
    web.run_app(
        compose(load_settings().downloader),
        host="0.0.0.0",
        port=8092,
        access_log=None,
        handler_cancellation=True,
    )


if __name__ == "__main__":
    main()
