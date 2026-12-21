.PHONY: help doctor sim bom fw hw-erc hw-drc clean

help:
	@echo "EdgeConix Amplifier — common targets"
	@echo ""
	@echo "  make check    Run docs-check, hw-check (EasyEDA source), bom and sim"
	@echo "  make rev-a-check     Run the input model with schematic coupling values"
	@echo "  make release-check   Verify Rev A model, inventory and checksums"
	@echo "  make doctor   Check local toolchain"
	@echo "  make sim      Run all ngspice (.sp) and Python (.py) testbenches under sim/"
	@echo "  make bom      Validate amp-core BOM CSV and print 100-unit cost rollup"
	@echo "  make fw       Build firmware (Phase B, if firmware/ exists)"
	@echo "  make hw-erc   Optional: run KiCad ERC on all projects (requires kicad-cli)"
	@echo "  make hw-drc   Optional: run KiCad DRC on all projects (requires kicad-cli)"
	@echo "  make clean    Remove local build artifacts"

doctor:
	@echo "Toolchain check:"
	@for tool in git ngspice python3 cmake; do \
		if command -v $$tool >/dev/null 2>&1; then \
			echo "  [ok]   $$tool -> $$(command -v $$tool)"; \
		else \
			echo "  [miss] $$tool"; \
		fi; \
	done
	@for tool in kicad-cli arm-none-eabi-gcc just; do \
		if command -v $$tool >/dev/null 2>&1; then \
			echo "  [ok]   $$tool -> $$(command -v $$tool)"; \
		else \
			echo "  [opt]  $$tool (not found)"; \
		fi; \
	done

sim:
	@./tools/run_sims.sh

bom:
	@python3 tools/bom/check_bom.py

fw:
	@if [ -f firmware/Makefile ]; then $(MAKE) -C firmware; \
	elif [ -f firmware/platformio.ini ]; then pio run -d firmware; \
	else echo "No firmware build configured yet (Phase B)."; fi

hw-erc:
	@./tools/kicad_check.sh erc

hw-drc:
	@./tools/kicad_check.sh drc

clean:
	@rm -rf build dist .pytest_cache
	@find . -name '__pycache__' -type d -prune -exec rm -rf {} +
	@echo "Cleaned local build artifacts."

.PHONY: check docs-check hw-check release-check
check: docs-check hw-check bom sim

docs-check:
	@python3 tools/check_project.py docs

hw-check:
	@python3 tools/check_project.py hardware
	@python3 tools/check_fit.py

.PHONY: rev-a-check
rev-a-check:
	@python3 tools/check_input.py

release-check: check
	@failed=0; python3 tools/check_input.py || failed=1; \
	python3 tools/check_project.py release || failed=1; exit $$failed

.PHONY: release-sums
release-sums: hw-check
	@python3 tools/check_project.py sums
