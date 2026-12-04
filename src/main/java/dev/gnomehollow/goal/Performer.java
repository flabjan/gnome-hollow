package dev.gnomehollow.goal;

import dev.gnomehollow.entity.GnomeEntity;
import dev.gnomehollow.village.MusicSessions;
import net.minecraft.server.level.ServerLevel;

/** Eén muzikant in een sessie: pakt een deel, zit met het bijbehorende instrument en speelt mee tot het nummer afgelopen is. */
public final class Performer {
	private MusicSessions.Session session;
	private int part = -1;

	public boolean active() {
		return this.part >= 0 && this.session != null;
	}

	public MusicSessions.Session session() {
		return this.session;
	}

	public boolean tryJoin(GnomeEntity g, MusicSessions.Session s) {
		int p = s.takePart(g.instrument());
		if (p < 0) return false;
		this.session = s;
		this.part = p;
		g.startAnim(g.instrumentAnim(p));    // zittend, met het instrument dat bij dit deel hoort
		return true;
	}

	/** Geeft false zodra het nummer voorbij is. */
	public boolean play(ServerLevel level, GnomeEntity g) {
		return this.active() && level.getGameTime() < this.session.end;
	}

	public void leave(GnomeEntity g) {
		if (this.session != null) this.session.release(this.part);
		boolean was = this.active();
		this.session = null;
		this.part = -1;
		if (was) g.stopAnim();
	}
}
