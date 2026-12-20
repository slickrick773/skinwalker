// Each asset spans the panel width. Black top and bottom margins are omitted.
.section .rodata.boot_art,"a",@progbits
.balign 4
.global skinwalker_boot_portrait, skinwalker_boot_portrait_end
skinwalker_boot_portrait:
.incbin "src/boot/portrait.rgb565"
skinwalker_boot_portrait_end:
.balign 4
.global skinwalker_boot_landscape, skinwalker_boot_landscape_end
skinwalker_boot_landscape:
.incbin "src/boot/landscape.rgb565"
skinwalker_boot_landscape_end:
