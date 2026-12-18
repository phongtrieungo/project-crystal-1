BUILD_DIR ?= build/phase-01
PYTHON ?= python3
WARNINGS = -std=c99 -Wall -Wextra -Wpedantic -Werror
CORE_INCLUDE = -Icore/include

ifeq ($(shell uname -s),Darwin)
CORE_LIBRARY = $(BUILD_DIR)/libcrystal_core.dylib
SHARED_FLAGS = -dynamiclib -Wl,-install_name,@rpath/libcrystal_core.dylib
CLIENT_RPATH = -Wl,-rpath,@loader_path
else
CORE_LIBRARY = $(BUILD_DIR)/libcrystal_core.so
SHARED_FLAGS = -shared
CLIENT_RPATH = -Wl,-rpath,'$$ORIGIN'
endif

.PHONY: phase01 phase01-check phase01-package phase02-party-check phase02-town-check phase02-encounter-check phase02-quest-check phase02-field-check phase02-targeting-check phase02-integrated-check phase02-presentation-check

phase01: $(BUILD_DIR)/headless-adapter $(BUILD_DIR)/abi-client

phase01-check: phase01
	$(BUILD_DIR)/abi-client
	$(PYTHON) specs/phase-01/check.py --case ABI-01 --case TRACE-01 --case SAVE-01 --case SAVE-02 --case SAVE-03 --case IMPORT-01 -- "$(abspath $(BUILD_DIR)/headless-adapter)"
	$(PYTHON) tests/phase-01/check_replay.py "$(abspath $(BUILD_DIR)/headless-adapter)"
	$(PYTHON) tests/phase-01/check_checkpoint.py "$(abspath $(BUILD_DIR)/headless-adapter)"

$(BUILD_DIR):
	mkdir -p "$@"

$(CORE_LIBRARY): core/src/crystal_core.c core/include/crystal_core.h | $(BUILD_DIR)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(WARNINGS) $(CORE_INCLUDE) -fPIC $(SHARED_FLAGS) $(LDFLAGS) -o "$@" "$<"

$(BUILD_DIR)/abi-client: tests/phase-01/abi_client.c core/include/crystal_core.h $(CORE_LIBRARY)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(WARNINGS) $(CORE_INCLUDE) $(LDFLAGS) $(CLIENT_RPATH) -o "$@" "$<" -L"$(BUILD_DIR)" -lcrystal_core

$(BUILD_DIR)/checkpoint_store.py: storage/checkpoint_store.py | $(BUILD_DIR)
	cp "$<" "$@"

$(BUILD_DIR)/local_import.py: tools/local_import.py | $(BUILD_DIR)
	cp "$<" "$@"

phase01-package: $(BUILD_DIR)/phase01-tools.tar

$(BUILD_DIR)/phase01-tools.tar: tools/package_phase01.py tools/local_import.py tools/fixtures/phase-01/cleared-revision-v1.fixture core/include/crystal_core.h $(CORE_LIBRARY)
	$(PYTHON) "$<" "$@" "$(CORE_LIBRARY)"

$(BUILD_DIR)/headless-adapter: tests/phase-01/headless_adapter.py $(CORE_LIBRARY) $(BUILD_DIR)/checkpoint_store.py $(BUILD_DIR)/local_import.py
	cp "$<" "$@"
	chmod +x "$@"


$(BUILD_DIR)/party-adapter: tests/phase-02/party_adapter.py $(CORE_LIBRARY) $(BUILD_DIR)/checkpoint_store.py $(BUILD_DIR)/local_import.py
	cp "$<" "$@"
	chmod +x "$@"

$(BUILD_DIR)/party-client: tests/phase-02/party_client.c core/include/crystal_core.h $(CORE_LIBRARY)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(WARNINGS) $(CORE_INCLUDE) $(LDFLAGS) $(CLIENT_RPATH) -o "$@" "$<" -L"$(BUILD_DIR)" -lcrystal_core

phase02-party-check: $(BUILD_DIR)/party-adapter $(BUILD_DIR)/party-client
	$(BUILD_DIR)/party-client
	$(PYTHON) specs/phase-02/check.py --case PH2-P03 -- "$(abspath $(BUILD_DIR)/party-adapter)"

phase02-town-check: phase02-party-check
	$(PYTHON) specs/phase-02/check.py --case PH2-P04 -- "$(abspath $(BUILD_DIR)/party-adapter)"

phase02-encounter-check: phase02-town-check
	$(PYTHON) specs/phase-02/check.py --case PH2-P05 -- "$(abspath $(BUILD_DIR)/party-adapter)"

phase02-quest-check: phase02-encounter-check
	$(PYTHON) specs/phase-02/check.py --case PH2-P06 -- "$(abspath $(BUILD_DIR)/party-adapter)"

phase02-field-check: phase02-quest-check
	$(PYTHON) specs/phase-02/check.py --case PH2-P07 -- "$(abspath $(BUILD_DIR)/party-adapter)"

phase02-targeting-check: phase02-field-check
	$(PYTHON) specs/phase-02/check.py --case PH2-P09 -- "$(abspath $(BUILD_DIR)/party-adapter)"

phase02-integrated-check: phase02-targeting-check
	$(PYTHON) specs/phase-02/check.py --case PH2-P10 -- "$(abspath $(BUILD_DIR)/party-adapter)"

phase02-presentation-check:
	@test -n "$(GODOT)" || (echo "Set GODOT=/path/to/Godot (4.6.1.stable.official.14d19694e)" >&2; exit 1)
	$(PYTHON) tests/phase-02/verify_presentation.py --godot "$(GODOT)"

.PHONY: phase03-passage-check

$(BUILD_DIR)/party_adapter.py: tests/phase-02/party_adapter.py $(BUILD_DIR)/checkpoint_store.py
	cp "$<" "$@"

$(BUILD_DIR)/campaign-adapter: tests/phase-03/campaign_adapter.py $(CORE_LIBRARY) $(BUILD_DIR)/party_adapter.py $(BUILD_DIR)/local_import.py
	cp "$<" "$@"
	chmod +x "$@"

$(BUILD_DIR)/passage-client: tests/phase-03/passage_client.c core/include/crystal_core.h $(CORE_LIBRARY)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(WARNINGS) $(CORE_INCLUDE) $(LDFLAGS) $(CLIENT_RPATH) -o "$@" "$<" -L"$(BUILD_DIR)" -lcrystal_core

phase03-passage-check: $(BUILD_DIR)/campaign-adapter $(BUILD_DIR)/passage-client
	$(BUILD_DIR)/passage-client
	$(PYTHON) specs/phase-03/check.py --case PH3-C01 -- "$(abspath $(BUILD_DIR)/campaign-adapter)"

.PHONY: phase03-training-check
phase03-training-check: $(BUILD_DIR)/campaign-adapter
	$(PYTHON) specs/phase-03/check.py --case PH3-C02 -- "$(abspath $(BUILD_DIR)/campaign-adapter)"

.PHONY: phase03-summit-check
phase03-summit-check: $(BUILD_DIR)/campaign-adapter
	$(PYTHON) specs/phase-03/check.py --case PH3-C03 -- "$(abspath $(BUILD_DIR)/campaign-adapter)"

.PHONY: phase03-beacon-check
phase03-beacon-check: $(BUILD_DIR)/campaign-adapter
	$(PYTHON) specs/phase-03/check.py --case PH3-C04 -- "$(abspath $(BUILD_DIR)/campaign-adapter)"

.PHONY: phase03-profiles-check
phase03-profiles-check: $(BUILD_DIR)/campaign-adapter
	$(PYTHON) specs/phase-03/check.py --case PH3-C05 -- "$(abspath $(BUILD_DIR)/campaign-adapter)"

.PHONY: phase03-travel-check
phase03-travel-check: $(BUILD_DIR)/campaign-adapter
	$(PYTHON) specs/phase-03/regions.py
	$(PYTHON) specs/phase-03/check.py --suite travel -- "$(abspath $(BUILD_DIR)/campaign-adapter)"
	$(PYTHON) specs/phase-03/check.py --case PH3-C01 --case PH3-C04 -- "$(abspath $(BUILD_DIR)/campaign-adapter)"
	$(PYTHON) -B tests/phase-03/verify_travel.py "$(abspath $(BUILD_DIR)/campaign-adapter)"

.PHONY: phase03-progression-check
phase03-progression-check: $(BUILD_DIR)/campaign-adapter
	$(PYTHON) specs/phase-03/regions.py
	$(PYTHON) specs/phase-03/check.py --suite regional -- "$(abspath $(BUILD_DIR)/campaign-adapter)"
	$(PYTHON) specs/phase-03/check.py --case PH3-C02 --case PH3-C03 --case PH3-C04 --case PH3-C05 -- "$(abspath $(BUILD_DIR)/campaign-adapter)"
	$(PYTHON) -B tests/phase-03/verify_progression.py "$(abspath $(BUILD_DIR)/campaign-adapter)"
