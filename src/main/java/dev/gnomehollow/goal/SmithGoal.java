package dev.gnomehollow.goal;

import dev.gnomehollow.entity.GnomeEntity;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Smid: hamert op het aambeeld (vonken), slijpt op de slijpsteen of stookt de oven, in de eigen smidse.
 * Een afgeronde hamerronde levert ijzernuggets op die in het vat bij het huis komen.
 */
public class SmithGoal extends WorkGoal {
	private int kind;   // 0 aambeeld, 1 slijpsteen, 2 oven

	public SmithGoal(GnomeEntity gnome) {
		super(gnome);
	}

	private static boolean isAnvil(BlockState s) { return s.is(Blocks.ANVIL) || s.is(Blocks.CHIPPED_ANVIL) || s.is(Blocks.DAMAGED_ANVIL); }
	private static boolean isFurnace(BlockState s) { return s.is(Blocks.FURNACE) || s.is(Blocks.BLAST_FURNACE); }

	@Override
	protected boolean findTarget(ServerLevel level) {
		if (!this.gnome.hasHome()) return false;
		BlockPos home = this.gnome.home();
		List<Integer> kinds = new ArrayList<>();
		Optional<BlockPos> anvil = GnomeUtil.findNearest(level, home, 12, 4, SmithGoal::isAnvil);
		Optional<BlockPos> grind = GnomeUtil.findNearest(level, home, 12, 4, s -> s.is(Blocks.GRINDSTONE));
		Optional<BlockPos> furnace = GnomeUtil.findNearest(level, home, 12, 4, SmithGoal::isFurnace);
		if (anvil.isPresent()) { kinds.add(0); kinds.add(0); kinds.add(0); }
		if (grind.isPresent()) kinds.add(1);
		if (furnace.isPresent()) kinds.add(2);
		if (kinds.isEmpty()) return false;
		this.kind = kinds.get(this.gnome.getRandom().nextInt(kinds.size()));
		this.target = this.kind == 0 ? anvil.get() : this.kind == 1 ? grind.get() : furnace.get();
		Optional<BlockPos> stand = GnomeUtil.findStandNear(level, this.target);
		if (stand.isEmpty()) return false;
		this.stand = stand.get();
		return true;
	}

	@Override
	protected int duration() {
		return this.kind == 0 ? 180 : 110;
	}

	@Override
	protected String animation() {
		return "work";   // met de hamer in de hand
	}

	@Override
	protected double reach() {
		return 2.6;
	}

	@Override
	protected boolean celebrates() {
		return false;
	}

	@Override
	protected int nextCooldown() {
		return 40 + this.gnome.getRandom().nextInt(100);
	}

	@Override
	protected void work(ServerLevel level, int t) {
		double x = this.target.getX() + 0.5, y = this.target.getY() + 1.0, z = this.target.getZ() + 0.5;
		switch (this.kind) {
			case 0 -> {
				if (t % 18 == 9) {
					level.playSound(null, this.target, SoundEvents.ANVIL_USE, SoundSource.NEUTRAL, 0.35F, 1.6F);
					level.sendParticles(ParticleTypes.CRIT, x, y, z, 5, 0.15, 0.05, 0.15, 0.2);
				}
			}
			case 1 -> {
				if (t % 20 == 0) level.playSound(null, this.target, SoundEvents.GRINDSTONE_USE, SoundSource.NEUTRAL, 0.4F, 1.1F);
				if (t % 10 == 0) level.sendParticles(ParticleTypes.CRIT, x, y, z, 2, 0.1, 0.05, 0.1, 0.15);
			}
			default -> {
				if (t % 12 == 0) {
					level.sendParticles(ParticleTypes.FLAME, x, y + 0.1, z, 2, 0.15, 0.1, 0.15, 0.01);
					level.sendParticles(ParticleTypes.SMOKE, x, y + 0.4, z, 2, 0.1, 0.1, 0.1, 0.01);
				}
			}
		}
	}

	@Override
	protected void finish(ServerLevel level, boolean completed) {
		if (!completed || this.kind != 0 || !this.gnome.hasHome()) return;
		ItemStack nuggets = new ItemStack(Items.IRON_NUGGET, 1 + this.gnome.getRandom().nextInt(3));
		if (!GnomeUtil.insertIntoNearbyContainer(level, this.gnome.home(), 12, nuggets)) this.gnome.spawnAtLocation(level, nuggets);
	}
}
