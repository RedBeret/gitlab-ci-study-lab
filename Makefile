SHELL := /bin/bash
PYTHON ?= python3
INTENT ?= data/intents/edge-a1.yml
RENDERED_CONFIG ?= artifacts/rendered/edge-a1.cfg
SIMULATOR_BASE_URL ?= http://cli-device-sim:8080
BACKUP_DIR ?= artifacts/backups
DEPLOY_SUMMARY ?= artifacts/deploy-summary/deploy-summary.json
VERIFY_SUMMARY ?= artifacts/deploy-summary/verify-summary.json
PACKAGE_OUTPUT ?= artifacts/package/gitlab-pipeline-study-lab-artifacts.zip
JUNIT_XML ?= artifacts/junit/integration.xml
ANSIBLE_INVENTORY ?= ansible/inventory.yml

.PHONY: bootstrap prepare-artifacts yaml-lint python-lint ansible-syntax validate render health-check deploy verify package-artifacts rollback reset ci-local demo test

bootstrap:
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -e ".[dev]"

prepare-artifacts:
	mkdir -p artifacts/rendered artifacts/backups artifacts/junit artifacts/deploy-summary artifacts/package .runtime/simulator

yaml-lint: prepare-artifacts
	yamllint .
	$(PYTHON) -m gitlab_pipeline_study_lab.cli validate-intent --intent $(INTENT) --summary artifacts/deploy-summary/validate-summary.json

python-lint:
	ruff check src tests

ansible-syntax:
	ansible-playbook --syntax-check -i $(ANSIBLE_INVENTORY) ansible/playbooks/deploy.yml
	ansible-playbook --syntax-check -i $(ANSIBLE_INVENTORY) ansible/playbooks/rollback.yml

validate:
	$(MAKE) yaml-lint
	$(MAKE) python-lint
	$(MAKE) ansible-syntax

render: prepare-artifacts
	$(PYTHON) -m gitlab_pipeline_study_lab.cli render-config --intent $(INTENT) --output $(RENDERED_CONFIG) --summary artifacts/deploy-summary/render-summary.json

health-check: prepare-artifacts
	$(PYTHON) -m gitlab_pipeline_study_lab.cli health-check --base-url $(SIMULATOR_BASE_URL) --summary artifacts/deploy-summary/health-check.json

deploy: prepare-artifacts
	ansible-playbook -i $(ANSIBLE_INVENTORY) ansible/playbooks/deploy.yml -e "rendered_config_path=$(RENDERED_CONFIG)" -e "backup_dir=$(BACKUP_DIR)" -e "deploy_summary_path=$(DEPLOY_SUMMARY)" -e "simulator_base_url=$(SIMULATOR_BASE_URL)"

verify: prepare-artifacts
	USE_EXTERNAL_SIMULATOR=1 SIMULATOR_BASE_URL=$(SIMULATOR_BASE_URL) RENDERED_CONFIG_PATH=$(RENDERED_CONFIG) pytest tests/test_integration.py --junitxml=$(JUNIT_XML) -q
	$(PYTHON) -m gitlab_pipeline_study_lab.cli verify-deployment --base-url $(SIMULATOR_BASE_URL) --hostname edge-a1 --rendered-config $(RENDERED_CONFIG) --summary $(VERIFY_SUMMARY)

package-artifacts: prepare-artifacts
	$(PYTHON) -m gitlab_pipeline_study_lab.cli package-artifacts --source artifacts --output $(PACKAGE_OUTPUT)

rollback: prepare-artifacts
	ansible-playbook -i $(ANSIBLE_INVENTORY) ansible/playbooks/rollback.yml -e "rollback_summary_path=artifacts/deploy-summary/rollback-summary.json" -e "simulator_base_url=$(SIMULATOR_BASE_URL)"

reset: prepare-artifacts
	$(PYTHON) -m gitlab_pipeline_study_lab.cli reset-simulator --base-url $(SIMULATOR_BASE_URL) --summary artifacts/deploy-summary/reset-summary.json

ci-local: prepare-artifacts
	$(MAKE) validate
	$(MAKE) render
	$(MAKE) health-check
	$(MAKE) deploy
	$(MAKE) verify
	$(MAKE) package-artifacts

demo: prepare-artifacts
	$(MAKE) reset
	$(MAKE) ci-local

test: prepare-artifacts
	$(MAKE) validate
	$(MAKE) render
	$(MAKE) verify

