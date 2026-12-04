package dev.gnomehollow.village;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.util.RandomSource;

/**
 * Lijst met gecomponeerde liedjes, gelezen uit assets/gnomehollow/gnome_songs.json. Elk liedje is een geluidsbestand
 * (sounds/entity/gnome/song_N.ogg). Eigen liedjes toevoegen kan zonder code: zie de README.
 */
public final class SongRegistry {
	public record Song(String id, String title, double seconds) {
		public int ticks() {
			return (int) Math.ceil(this.seconds * 20.0);
		}
	}

	private static final List<Song> SONGS = new ArrayList<>();

	private SongRegistry() {}

	public static void load() {
		SONGS.clear();
		try (InputStream in = SongRegistry.class.getResourceAsStream("/assets/gnomehollow/gnome_songs.json")) {
			if (in == null) return;
			JsonObject root = JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
			JsonArray arr = root.getAsJsonArray("songs");
			for (JsonElement e : arr) {
				JsonObject o = e.getAsJsonObject();
				SONGS.add(new Song(o.get("id").getAsString(), o.has("title") ? o.get("title").getAsString() : o.get("id").getAsString(),
						o.get("seconds").getAsDouble()));
			}
		} catch (Exception e) {
			System.err.println("[gnomehollow] Kon gnome_songs.json niet lezen: " + e);
		}
	}

	public static List<Song> all() {
		return SONGS;
	}

	/** Kiest een liedje, niet hetzelfde als het vorige (als er meer dan een is). */
	public static int pick(RandomSource random, int avoid) {
		int n = SONGS.size();
		if (n <= 1) return 0;
		int i = random.nextInt(n);
		if (i == avoid) i = (i + 1 + random.nextInt(n - 1)) % n;
		return i;
	}
}
