package dev.gnomehollow.village;

import dev.gnomehollow.ModSounds;
import java.util.HashMap;
import java.util.Map;
import java.util.WeakHashMap;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;

/**
 * Maximaal één muzieksessie tegelijk per dorp (zoals bij de Ribbits: één band, één leider). Een sessie speelt een
 * gecomponeerd nummer in zijn geheel af; de muzikanten zitten er met hun instrument bij.
 */
public final class MusicSessions {
	public static final int PARTS = 4;

	public static final class Session {
		public final int song;
		public final long start;
		public final long end;
		public final BlockPos spot;
		public final boolean[] taken = new boolean[PARTS];
		public int leaderId;

		Session(int song, long start, long end, BlockPos spot, int leaderId) {
			this.song = song;
			this.start = start;
			this.end = end;
			this.spot = spot;
			this.leaderId = leaderId;
		}

		public int takenCount() {
			int n = 0;
			for (boolean b : this.taken) if (b) n++;
			return n;
		}

		public int takePart(int preferred) {
			if (preferred >= 0 && preferred < PARTS && !this.taken[preferred]) {
				this.taken[preferred] = true;
				return preferred;
			}
			for (int i = 0; i < PARTS; i++) {
				if (!this.taken[i]) {
					this.taken[i] = true;
					return i;
				}
			}
			return -1;
		}

		public void release(int part) {
			if (part >= 0 && part < PARTS) this.taken[part] = false;
		}
	}

	private static final Map<ServerLevel, Map<Long, Session>> SESSIONS = new WeakHashMap<>();
	/** Per dorp: laatst gespeeld liedje, dag en aantal liedjes die dag. */
	private static final Map<ServerLevel, Map<Long, long[]>> HISTORY = new WeakHashMap<>();

	private MusicSessions() {}

	public static Session get(ServerLevel level, long villageKey) {
		Map<Long, Session> m = SESSIONS.get(level);
		if (m == null) return null;
		Session s = m.get(villageKey);
		if (s != null && level.getGameTime() >= s.end) {
			m.remove(villageKey);
			return null;
		}
		return s;
	}

	public static int lastSong(ServerLevel level, long villageKey) {
		long[] h = HISTORY.computeIfAbsent(level, l -> new HashMap<>()).get(villageKey);
		return h == null ? -1 : (int) h[0];
	}

	/** Hoeveel liedjes er vandaag al in dit dorp zijn gespeeld. */
	public static int playedToday(ServerLevel level, long villageKey) {
		long[] h = HISTORY.computeIfAbsent(level, l -> new HashMap<>()).get(villageKey);
		return (h == null || h[1] != DayTracker.dayIndex(level)) ? 0 : (int) h[2];
	}

	/** Start een nummer als er nog geen sessie is en het geluid begint meteen. Geeft null als er geen liedjes zijn. */
	public static Session create(ServerLevel level, long villageKey, BlockPos spot, int leaderId, int song) {
		Session existing = get(level, villageKey);
		if (existing != null) return existing;
		var songs = SongRegistry.all();
		if (songs.isEmpty() || ModSounds.SONGS.isEmpty()) return null;
		int idx = Math.floorMod(song, songs.size());
		long start = level.getGameTime();
		Session created = new Session(idx, start, start + songs.get(idx).ticks(), spot, leaderId);
		SESSIONS.computeIfAbsent(level, l -> new HashMap<>()).put(villageKey, created);
		Map<Long, long[]> hist = HISTORY.computeIfAbsent(level, l -> new HashMap<>());
		long[] h = hist.get(villageKey);
		long day = DayTracker.dayIndex(level);
		long count = (h != null && h[1] == day) ? h[2] + 1 : 1;
		hist.put(villageKey, new long[] {idx, day, count});
		level.playSound(null, spot, ModSounds.SONGS.get(idx), SoundSource.NEUTRAL, 1.4F, 1.0F);
		return created;
	}
}
