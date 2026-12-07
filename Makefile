.PHONY: help doctor sim bom fw hw-erc hw-drc clean

help:
	@echo "EdgeConix Amplifier — common targets"
	@echo ""
	@echo "  make doctor   Check local toolchain"
	@echo "  make sim      Run all ngspice (.sp) and Python (.py) testbenches under sim/"
	@echo "  make bom      Validate amp-core BOM CSV and print 100-unit cost rollup"
	@echo "  make fw       Build firmware (Phase B, if firmware/ exists)"
	@echo "  make hw-erc   Run KiCad ERC on all projects (requires kicad-cli)"
	@echo "  make hw-drc   Run KiCad DRC on all projects (requires kicad-cli)"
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
