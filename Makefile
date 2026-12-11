# ---------------------------------------------------------------------------
# Bare-metal x86 build: two flat 16-bit binaries concatenated into a bootable
# floppy image.
#
#   make          build build/snake.img
#   make run      boot it in QEMU (window if there is a display, else curses)
#   make test     boot it headless and check the greeting arrives on serial
#   make debug    boot it stopped, waiting for GDB on :1234
#   make web      build build/web/, a browser version running on v86, plus
#                 the slide decks (deck/, toycpu/deck/) under build/web/
#   make serve    serve build/web/ on http://localhost:8086
#   make clean    remove build/
# ---------------------------------------------------------------------------

NASM  := nasm
SRC   := src
BUILD := build

# 1.44 MB - a classic floppy geometry that every BIOS recognises.
IMG_SIZE := 1474560
SECTOR   := 512

IMG         := $(BUILD)/snake.img
MAIN_SRC    := $(SRC)/main.asm
MAIN_DEPS   := $(wildcard $(SRC)/lib/*.inc)
SECTORS_INC := $(BUILD)/main_sectors.inc

ifeq ($(shell command -v $(NASM) 2>/dev/null),)
$(error $(NASM) not found - install it with: sudo apt install nasm)
endif

.PHONY: all run run-gtk run-curses test debug web serve clean
all: $(IMG)

$(BUILD):
	@mkdir -p $(BUILD)

# Stage 2 is built first: stage 1 cannot be assembled until we know how many
# sectors of it there are to load.
$(BUILD)/main.bin: $(MAIN_SRC) $(MAIN_DEPS) | $(BUILD)
	$(NASM) -f bin -I $(SRC)/ -o $@ $<

$(SECTORS_INC): $(BUILD)/main.bin
	@sectors=$$(( ( $$(wc -c < $<) + $(SECTOR) - 1 ) / $(SECTOR) )); \
	 [ $$sectors -gt 0 ] || sectors=1; \
	 echo "%define MAIN_SECTORS $$sectors" > $@; \
	 echo "stage 2 is $$(wc -c < $<) bytes, $$sectors sector(s)"

$(BUILD)/boot.bin: $(SRC)/boot.asm $(SECTORS_INC) | $(BUILD)
	$(NASM) -f bin -I $(SRC)/ -I $(BUILD)/ -o $@ $<

$(IMG): $(BUILD)/boot.bin $(BUILD)/main.bin
	cat $(BUILD)/boot.bin $(BUILD)/main.bin > $@
	truncate -s $(IMG_SIZE) $@
	@echo "built $@"

run: $(IMG)
	./run.sh

run-gtk: $(IMG)
	./run.sh --gtk

run-curses: $(IMG)
	./run.sh --curses

# QEMU keeps running after the guest halts, so the run is capped and we then
# look at what the program managed to say.  The output goes to a file rather
# than through a pipe on purpose: QEMU block-buffers a piped stdout, and the
# buffer is lost when timeout kills it.
test: $(IMG)
	@rm -f $(BUILD)/test-serial.log
	@timeout 5 ./run.sh --serial > $(BUILD)/test-serial.log 2>&1 || true
	@sed -e '/terminating on signal/d' $(BUILD)/test-serial.log
	@if grep -q "Hello, World!" $(BUILD)/test-serial.log; then \
	   echo "PASS: greeting seen on COM1"; \
	 else \
	   echo "FAIL: no greeting on COM1"; exit 1; \
	 fi

debug: $(IMG)
	./run.sh --debug

# The browser version: the same floppy image, booted by v86 (an x86 emulator
# compiled to WebAssembly).  v86 itself comes from a CDN, so build/web/ is
# just the page and the image.  It has to be served over HTTP - browsers do
# not let a file:// page fetch the image.
WEB := $(BUILD)/web

DECK   := $(shell find deck -type f)
TOYDECK := $(shell find toycpu/deck -type f)

web: $(WEB)/index.html $(WEB)/snake.img $(WEB)/deck/index.html $(WEB)/toycpu/deck/index.html toycpu-alt

$(WEB)/index.html: web/index.html | $(BUILD)
	@mkdir -p $(WEB)
	cp $< $@

$(WEB)/snake.img: $(IMG)
	@mkdir -p $(WEB)
	cp $< $@

# The slide deck is static files: copy the whole directory.
$(WEB)/deck/index.html: $(DECK) | $(BUILD)
	@mkdir -p $(WEB)
	rm -rf $(WEB)/deck
	cp -r deck $(WEB)/deck

$(WEB)/toycpu/deck/index.html: $(TOYDECK) | $(BUILD)
	@mkdir -p $(WEB)/toycpu
	rm -rf $(WEB)/toycpu/deck
	cp -r toycpu/deck $(WEB)/toycpu/deck

# A second version of the toy CPU deck lives on the branch toycpu-data1-hlt
# (no DEC; the constant 1 at F doubles as HLT). Copy its toycpu/deck to
# toycpu-data1/deck/. Skipped with a note when that branch isn't fetched.
TOYDECK_ALT_REF := origin/toycpu-data1-hlt

.PHONY: toycpu-alt
toycpu-alt: | $(BUILD)
	@if git rev-parse -q --verify $(TOYDECK_ALT_REF) >/dev/null; then \
	  rm -rf $(WEB)/toycpu-data1 $(BUILD)/toycpu-alt && mkdir -p $(WEB)/toycpu-data1 $(BUILD)/toycpu-alt && \
	  git archive $(TOYDECK_ALT_REF) toycpu/deck | tar -x -C $(BUILD)/toycpu-alt && \
	  mv $(BUILD)/toycpu-alt/toycpu/deck $(WEB)/toycpu-data1/deck && rm -rf $(BUILD)/toycpu-alt && \
	  echo "toycpu-data1/deck from $(TOYDECK_ALT_REF)"; \
	else echo "skipping toycpu-data1/deck: $(TOYDECK_ALT_REF) not fetched (git fetch origin toycpu-data1-hlt)"; fi

serve: web
	@echo "open http://localhost:8086/"
	python3 -m http.server 8086 --bind 127.0.0.1 --directory $(WEB)

clean:
	rm -rf $(BUILD)
