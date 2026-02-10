DEVICE ?= /dev/serial/by-id/usb-MicroPython_Pyboard_Virtual_Comm_Port_in_FS_Mode_3254335D3037-if01
MPREMOTE ?= mpremote
ASYNCPIN_DIR ?= $(HOME)/micropython-asyncpin
AIOREPL_FILE ?= $(HOME)/micropython2/lib/micropython-lib/micropython/aiorepl/aiorepl.py

.PHONY: deploy run reset clean test-buttons

deploy:
	$(MPREMOTE) connect $(DEVICE) \
	    fs cp $(ASYNCPIN_DIR)/asyncpin.py :asyncpin.py + \
	    fs cp $(AIOREPL_FILE) :aiorepl.py + \
	    fs cp src/config.py :config.py + \
	    fs cp src/display.py :display.py + \
	    fs cp src/ble.py :ble.py + \
	    fs cp src/game.py :game.py + \
	    fs cp src/input.py :input.py + \
	    fs cp src/main.py :snake_main.py

run:
	$(MPREMOTE) connect $(DEVICE) resume run src/main.py

# Interactive mode with aiorepl
interact:
	$(MPREMOTE) connect $(DEVICE) repl

# Test buttons via REPL commands
test-up:
	$(MPREMOTE) connect $(DEVICE) resume exec "import main; main.button_triggers['up'].set()"

test-down:
	$(MPREMOTE) connect $(DEVICE) resume exec "import main; main.button_triggers['down'].set()"

test-left:
	$(MPREMOTE) connect $(DEVICE) resume exec "import main; main.button_triggers['left'].set()"

test-right:
	$(MPREMOTE) connect $(DEVICE) resume exec "import main; main.button_triggers['right'].set()"

reset:
	$(MPREMOTE) connect $(DEVICE) reset

clean:
	$(MPREMOTE) connect $(DEVICE) \
	    fs rm :asyncpin.py + \
	    fs rm :aiorepl.py + \
	    fs rm :config.py + \
	    fs rm :display.py + \
	    fs rm :ble.py + \
	    fs rm :game.py + \
	    fs rm :input.py + \
	    fs rm :snake_main.py || true
