// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.spike;

import forge.gamemodes.match.HostedMatch;
import forge.gui.download.GuiDownloadService;
import forge.gui.interfaces.IGuiBase;
import forge.gui.interfaces.IGuiGame;
import forge.item.PaperCard;
import forge.localinstance.skin.FSkinProp;
import forge.localinstance.skin.ISkinImage;
import forge.sound.IAudioClip;
import forge.sound.IAudioMusic;
import forge.util.FSerializableFunction;
import forge.util.ImageFetcher;
import java.io.File;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import java.util.function.Consumer;
import org.jupnp.UpnpServiceConfiguration;

/**
 * A GUI with no screen: every call either runs inline or returns a neutral value. Forge's model layer needs some
 * {@link IGuiBase} to find its resource directory ({@code forge-gui/res}). Modelled on Forge's own
 * {@code forge-gui/tools/java/ForgeMatrixWriter.HeadlessGui}.
 */
final class HeadlessGui implements IGuiBase {
    private final String assetsDir;

    HeadlessGui(Path forgeGuiDir) {
        this.assetsDir = forgeGuiDir.toAbsolutePath().normalize() + File.separator;
    }

    @Override
    public boolean isRunningOnDesktop() {
        return true;
    }

    @Override
    public boolean isLibgdxPort() {
        return false;
    }

    @Override
    public String getCurrentVersion() {
        return "brewbot-engine-spike";
    }

    @Override
    public String getUserAgent() {
        return "brewbot-engine-spike";
    }

    @Override
    public void invokeInEdtNow(Runnable runnable) {
        runnable.run();
    }

    @Override
    public void invokeInEdtLater(Runnable runnable) {
        runnable.run();
    }

    @Override
    public void invokeInEdtAndWait(Runnable proc) {
        proc.run();
    }

    @Override
    public void runBackgroundTask(String message, Runnable task) {
        task.run();
    }

    @Override
    public boolean isGuiThread() {
        return false;
    }

    @Override
    public String getAssetsDir() {
        return assetsDir;
    }

    @Override
    public ImageFetcher getImageFetcher() {
        return null;
    }

    @Override
    public ISkinImage getSkinIcon(FSkinProp skinProp) {
        return null;
    }

    @Override
    public ISkinImage getUnskinnedIcon(String path) {
        return null;
    }

    @Override
    public ISkinImage getCardArt(PaperCard card, boolean backFace) {
        return null;
    }

    @Override
    public ISkinImage createLayeredImage(PaperCard card, FSkinProp background, String overlayFilename, float opacity) {
        return null;
    }

    @Override
    public void clearImageCache() {}

    @Override
    public String encodeSymbols(String str, boolean formatReminderText) {
        return str;
    }

    @Override
    public int getAvatarCount() {
        return 0;
    }

    @Override
    public int getSleevesCount() {
        return 0;
    }

    @Override
    public float getScreenScale() {
        return 1.0f;
    }

    @Override
    public void preventSystemSleep(boolean preventSleep) {}

    @Override
    public void download(GuiDownloadService service, Consumer<Boolean> callback) {
        callback.accept(false);
    }

    @Override
    public void copyToClipboard(String text) {}

    @Override
    public void browseToUrl(String url) {}

    @Override
    public void showCardList(String title, String message, List<PaperCard> list) {}

    @Override
    public boolean showBoxedProduct(String title, String message, List<PaperCard> list) {
        return false;
    }

    @Override
    public void showBugReportDialog(String title, String text, boolean showExitAppBtn) {
        System.err.println("[forge bug report] " + title + "\n" + text);
    }

    @Override
    public void showImageDialog(ISkinImage image, String message, String title) {}

    @Override
    public int showOptionDialog(String message, String title, FSkinProp icon, List<String> options, int defaultOption) {
        return defaultOption;
    }

    @Override
    public String showInputDialog(
            String message,
            String title,
            FSkinProp icon,
            String initialInput,
            List<String> inputOptions,
            boolean isNumeric) {
        return initialInput;
    }

    @Override
    public String showFileDialog(String title, String defaultDir) {
        return defaultDir;
    }

    @Override
    public File getSaveFile(File defaultFile) {
        return defaultFile;
    }

    @Override
    public <T> List<T> order(
            String title,
            String top,
            int remainingObjectsMin,
            int remainingObjectsMax,
            List<T> sourceChoices,
            List<T> destChoices) {
        return destChoices;
    }

    @Override
    public <T> List<T> getChoices(
            String message,
            int min,
            int max,
            Collection<T> choices,
            Collection<T> selected,
            FSerializableFunction<T, String> display) {
        return new ArrayList<>(selected);
    }

    @Override
    public PaperCard chooseCard(String title, String message, List<PaperCard> list) {
        return list.isEmpty() ? null : list.get(0);
    }

    @Override
    public boolean isSupportedAudioFormat(File file) {
        return false;
    }

    @Override
    public IAudioClip createAudioClip(String filename) {
        return null;
    }

    @Override
    public IAudioMusic createAudioMusic(String filename) {
        return null;
    }

    @Override
    public void startAltSoundSystem(String filename, boolean isSynchronized) {}

    @Override
    public void showSpellShop() {}

    @Override
    public void showBazaar() {}

    @Override
    public IGuiGame getNewGuiGame() {
        return null;
    }

    @Override
    public HostedMatch hostMatch() {
        return null;
    }

    @Override
    public UpnpServiceConfiguration getUpnpPlatformService() {
        return null;
    }

    @Override
    public boolean hasNetGame() {
        return false;
    }
}
