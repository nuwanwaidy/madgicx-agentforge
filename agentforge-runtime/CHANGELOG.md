# Changelog

## [0.4.1](https://github.com/Madgicx/madgicx-agentforge/compare/runtime-v0.4.0...runtime-v0.4.1) (2026-08-25)


### Bug Fixes

* **tests:** stop a test-only dep from blinding the langchain canary ([8941ca3](https://github.com/Madgicx/madgicx-agentforge/commit/8941ca3e9636458a8b83678b40d34e9707ec8831))
* **tests:** stop a test-only dep from blinding the langchain canary ([33363bd](https://github.com/Madgicx/madgicx-agentforge/commit/33363bd03866fbae963c0c9e5c29ee4a2ea91393))

## [0.4.0](https://github.com/Madgicx/madgicx-agentforge/compare/runtime-v0.3.0...runtime-v0.4.0) (2026-08-24)


### Features

* **widgets:** schema-first widget framework — Python emitter + React renderer ([71f157e](https://github.com/Madgicx/madgicx-agentforge/commit/71f157ea05638f890d673a70f18bcd185039642d))
* **widgets:** schema-first widget framework with a Python emitter and React renderer ([5f2dbb0](https://github.com/Madgicx/madgicx-agentforge/commit/5f2dbb04c674b190aa9e8c207f38424fad6bb498))


### Bug Fixes

* **widgets:** construct Row explicitly so the dataset annotation is honest ([f0d3e55](https://github.com/Madgicx/madgicx-agentforge/commit/f0d3e55f044cefeaced32aff4d0610da7675cd06))

## [0.3.0](https://github.com/Madgicx/madgicx-agentforge/compare/runtime-v0.2.1...runtime-v0.3.0) (2026-07-22)


### Features

* **security:** add the stateless write-approval policy + record vocabulary ([e147391](https://github.com/Madgicx/madgicx-agentforge/commit/e1473910c4ee53dc3bdaed65dcf9ef3d458b60e1))
* **security:** add the stateless write-approval policy + record vocabulary ([aad7fa2](https://github.com/Madgicx/madgicx-agentforge/commit/aad7fa2c035ed709a39d61163ad718acf5151ea2))

## [0.2.1](https://github.com/Madgicx/madgicx-agentforge/compare/runtime-v0.2.0...runtime-v0.2.1) (2026-07-22)


### Bug Fixes

* **usage:** restore Anthropic's reasoning-token count that langchain drops ([d2a5aa8](https://github.com/Madgicx/madgicx-agentforge/commit/d2a5aa8258bdd99b587b1e22a46a20bf08a81a91))
* **usage:** restore Anthropic's reasoning-token count that langchain drops ([e5f7591](https://github.com/Madgicx/madgicx-agentforge/commit/e5f75915a9740193a21f50aaea126b80fbe837e8))

## [0.2.0](https://github.com/Madgicx/madgicx-agentforge/compare/runtime-v0.1.3...runtime-v0.2.0) (2026-07-15)


### Features

* **llm:** add NormalizedUsage + extract_usage for provider-neutral token accounting ([1a3e7af](https://github.com/Madgicx/madgicx-agentforge/commit/1a3e7afc2f5164f314a6436d5c8f3e440d82ab56))
* **llm:** add supports_reasoning + supports_prompt_caching capability flags ([051a0fd](https://github.com/Madgicx/madgicx-agentforge/commit/051a0fddbb4275b1b6d2c379d89e6a32a2a11689))
* **llm:** contract test coupling capability flags to the usage path ([0d68aff](https://github.com/Madgicx/madgicx-agentforge/commit/0d68affd59625a2910db5c1bce291924196be237))
* **llm:** declare per-provider reasoning + prompt-caching support ([5ce9c24](https://github.com/Madgicx/madgicx-agentforge/commit/5ce9c24779eaa596fde85f11658145bc05d96767))
* **llm:** reasoning + prompt caching + normalized usage capabilities (ADR-0014 Phase A) ([98f520f](https://github.com/Madgicx/madgicx-agentforge/commit/98f520f1cf71c96cfe0077c981c25fa0f115f572))

## [0.1.3](https://github.com/Madgicx/madgicx-agentforge/compare/runtime-v0.1.2...runtime-v0.1.3) (2026-05-28)


### Bug Fixes

* **release:** gate publish on releases_created (manifest mode) ([8cc84d6](https://github.com/Madgicx/madgicx-agentforge/commit/8cc84d6ff5171cc74a935c448cf0bdea53653b2d))
* **runtime:** point package URLs at the Madgicx fork ([2da8ef1](https://github.com/Madgicx/madgicx-agentforge/commit/2da8ef197ed05372f9579261a2171a36e617023a))

## [0.1.2](https://github.com/Madgicx/madgicx-agentforge/compare/runtime-v0.1.1...runtime-v0.1.2) (2026-05-28)


### Bug Fixes

* **release:** trigger release-please on main, not master ([1d5c2d3](https://github.com/Madgicx/madgicx-agentforge/commit/1d5c2d35dc220591773f0090292172064b405e8c))
* **release:** trigger release-please workflows on main, not master ([4fc296e](https://github.com/Madgicx/madgicx-agentforge/commit/4fc296e59ff8d51cbc2b04cc3f2ec8455b0416b5))
