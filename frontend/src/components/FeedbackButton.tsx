import { useState } from 'react';
import { Modal, Button, TextInput, Textarea, Tooltip, Affix } from '@mantine/core';
import { useDisclosure } from '@mantine/hooks';
import { IconMessageCircle, IconSend } from '@tabler/icons-react';
import { api } from '../api';

export function FeedbackButton() {
    const [opened, { open, close }] = useDisclosure(false);
    const [loading, setLoading] = useState(false);
    const [form, setForm] = useState({ name: '', zalo: '', content: '' });

    const handleSubmit = async () => {
        if (!form.name || !form.zalo || !form.content) {
            alert("Vui lòng nhập đầy đủ thông tin!");
            return;
        }

        setLoading(true);
        try {
            await api.post('/feedback', form);
            close();
            setForm({ name: '', zalo: '', content: '' });
            alert("Cảm ơn góp ý của bạn! Chúng tôi đã nhận được.");
        } catch (error) {
            console.error(error);
            alert("Có lỗi xảy ra khi gửi góp ý. Vui lòng thử lại sau.");
        } finally {
            setLoading(false);
        }
    };

    return (
        <>
            <Affix position={{ bottom: 20, right: 20 }}>
                <Tooltip label="Gửi góp ý" withArrow>
                    <Button
                        leftSection={<IconMessageCircle size={20} />}
                        radius="xl"
                        size="md"
                        color="orange"
                        className="shadow-lg transition-transform hover:scale-105"
                        onClick={open}
                    >
                        Góp ý
                    </Button>
                </Tooltip>
            </Affix>

            <Modal title="Gửi Góp Ý / Báo Lỗi" opened={opened} onClose={close} centered radius="md">
                <div className="flex flex-col gap-4">
                    <TextInput
                        label="Tên của bạn"
                        placeholder="Nhập tên..."
                        value={form.name}
                        onChange={(e) => setForm({ ...form, name: e.target.value })}
                        required
                    />
                    <TextInput
                        label="Số Zalo liên hệ"
                        placeholder="0912..."
                        value={form.zalo}
                        onChange={(e) => setForm({ ...form, zalo: e.target.value })}
                        required
                    />
                    <Textarea
                        label="Nội dung góp ý"
                        placeholder="Bạn gặp vấn đề gì hay muốn thêm tính năng gì?"
                        minRows={4}
                        value={form.content}
                        onChange={(e) => setForm({ ...form, content: e.target.value })}
                        required
                    />

                    <div className="flex justify-end mt-2">
                        <Button
                            leftSection={<IconSend size={16} />}
                            onClick={handleSubmit}
                            loading={loading}
                            color="blue"
                        >
                            Gửi ngay
                        </Button>
                    </div>

                    <p className="text-xs text-center text-gray-400 mt-2">
                        Góp ý sẽ được gửi trực tiếp đến đội ngũ phát triển qua Telegram.
                    </p>
                </div>
            </Modal>
        </>
    );
}
