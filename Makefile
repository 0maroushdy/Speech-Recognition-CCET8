# ──────────────────────────────────────────────────────────────────────
# Makefile – ATmega32A Speech Recognition System
# ──────────────────────────────────────────────────────────────────────

# MCU and clock
MCU        = atmega32
F_CPU      = 16000000UL

# Programmer (adjust to your setup)
PROGRAMMER = usbasp
PORT       =

# Toolchain
CC         = avr-gcc
OBJCOPY    = avr-objcopy
AVRDUDE    = avrdude
SIZE       = avr-size

# Directories
SRCDIR     = src
INCDIR     = include
OBJDIR     = obj
BINDIR     = bin

# Source files
SRCS       = $(wildcard $(SRCDIR)/*.c)
OBJS       = $(SRCS:$(SRCDIR)/%.c=$(OBJDIR)/%.o)
TARGET     = $(BINDIR)/speech_recog

# Compiler flags
CFLAGS     = -mmcu=$(MCU) \
             -DF_CPU=$(F_CPU) \
             -I$(INCDIR) \
             -Os \
             -Wall -Wextra \
             -std=c99 \
             -funsigned-char \
             -funsigned-bitfields \
             -fpack-struct \
             -fshort-enums

LDFLAGS    = -mmcu=$(MCU) -lm

# ──────────────────────────────────────────────────────────────────────
# Targets
# ──────────────────────────────────────────────────────────────────────

.PHONY: all clean flash fuses size

all: $(TARGET).hex size

$(OBJDIR)/%.o: $(SRCDIR)/%.c | $(OBJDIR)
	$(CC) $(CFLAGS) -c $< -o $@

$(TARGET).elf: $(OBJS) | $(BINDIR)
	$(CC) $(LDFLAGS) $(OBJS) -o $@

$(TARGET).hex: $(TARGET).elf
	$(OBJCOPY) -O ihex -R .eeprom $< $@

$(OBJDIR):
	mkdir -p $(OBJDIR)

$(BINDIR):
	mkdir -p $(BINDIR)

size: $(TARGET).elf
	@echo ""
	@echo "──── Memory Usage ────"
	$(SIZE) --mcu=$(MCU) --format=avr $<

clean:
	rm -rf $(OBJDIR) $(BINDIR)

# ── Flash ──────────────────────────────────────────────────────────
flash: $(TARGET).hex
	$(AVRDUDE) -c $(PROGRAMMER) -p $(MCU) -U flash:w:$<:i

# ── Fuse settings (16 MHz external crystal, no JTAG) ──────────────
# LOW  = 0xFF  (external crystal, max start-up time)
# HIGH = 0xD9  (JTAG disabled, boot size 256 words, EESAVE off)
fuses:
	$(AVRDUDE) -c $(PROGRAMMER) -p $(MCU) \
	    -U lfuse:w:0xFF:m \
	    -U hfuse:w:0xD9:m
