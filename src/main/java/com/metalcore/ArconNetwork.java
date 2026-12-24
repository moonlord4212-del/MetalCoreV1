package com.metalcore;

import java.util.Optional;
import java.util.function.Supplier;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.network.NetworkEvent;
import net.minecraftforge.network.NetworkRegistry;
import net.minecraftforge.network.PacketDistributor;
import net.minecraftforge.network.simple.SimpleChannel;

public final class ArconNetwork {
    private static final String PROTOCOL = "1";
    private static final SimpleChannel CHANNEL = NetworkRegistry.newSimpleChannel(
            new ResourceLocation(MetalCore.MOD_ID, "main"),
            () -> PROTOCOL,
            PROTOCOL::equals,
            PROTOCOL::equals
    );

    private static boolean registered;

    private ArconNetwork() {}

    public static void register() {
        if (registered) return;
        CHANNEL.registerMessage(0, ShieldTurnPenaltyPacket.class,
                ShieldTurnPenaltyPacket::encode,
                ShieldTurnPenaltyPacket::decode,
                ShieldTurnPenaltyPacket::handle,
                Optional.of(net.minecraftforge.network.NetworkDirection.PLAY_TO_CLIENT));
        registered = true;
    }

    public static void sendTurnPenalty(ServerPlayer player, int durationTicks, double slowdownPercent) {
        CHANNEL.send(PacketDistributor.PLAYER.with(() -> player),
                new ShieldTurnPenaltyPacket(durationTicks, slowdownPercent));
    }

    public record ShieldTurnPenaltyPacket(int durationTicks, double slowdownPercent) {
        public static void encode(ShieldTurnPenaltyPacket packet, FriendlyByteBuf buffer) {
            buffer.writeVarInt(packet.durationTicks());
            buffer.writeDouble(packet.slowdownPercent());
        }

        public static ShieldTurnPenaltyPacket decode(FriendlyByteBuf buffer) {
            return new ShieldTurnPenaltyPacket(buffer.readVarInt(), buffer.readDouble());
        }

        public static void handle(ShieldTurnPenaltyPacket packet,
                                  Supplier<NetworkEvent.Context> contextSupplier) {
            NetworkEvent.Context context = contextSupplier.get();
            context.enqueueWork(() -> DistExecutor.unsafeRunWhenOn(Dist.CLIENT,
                    () -> () -> ArconClientEvents.applyPostBlockTurnPenalty(
                            packet.durationTicks(), packet.slowdownPercent())));
            context.setPacketHandled(true);
        }
    }
}
